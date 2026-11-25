#!/usr/bin/env python3
"""小样质检的基础工具。不改题包；结果写到标准输出或 --out 文件。

  sampleqc unpack <压缩包> <目标目录>        检查大小和磁盘余量后解压（zip / tar.gz / tgz / tar），拒绝越界路径，列出嵌套压缩包
  sampleqc inventory <包目录> [--out f.json]  每道题有什么：题面、判分、参考解、环境、轨迹数、验证记录、报告；标出可疑文件
  sampleqc stats <包目录> [--out f.json]      按每次运行的 result.json 重算：通过率（排除基建失败）、超时、API 中断、轮次（主会话 / 含子代理）
  sampleqc bench-fetch <名字|仓库URL>          把原基准浅克隆到 ~/bench-cache/（已有就更新）
  sampleqc oracle <题目录> [--runs 2]         用 harbor 跑参考解（oracle）和空提交（nop），各 runs 次，看是否 1 / 0

轨迹格式按 harbor（trial 目录里有 result.json、agent/trajectory.json）。其他格式的包，stats 会说找不到运行记录，这时自己读包里的记录。
"""
import collections, json, os, re, shutil, subprocess, sys, tarfile, zipfile
from pathlib import Path

HOME = Path.home()
BENCH = {
    "tb": "https://github.com/harbor-framework/terminal-bench",
    "tbs": "https://github.com/harbor-framework/terminal-bench-science",
    "ale": "https://github.com/rdi-berkeley/agents-last-exam",
    "osworld": "https://github.com/xlang-ai/OSWorld",
    "osworld-science": "https://github.com/DiscoAILab/OSWorld-Science",
    "critpt": "https://github.com/CritPt-Benchmark/CritPt",
    "edgebench": "https://github.com/ByteDance-Seed/EdgeBench",
    "tb-pro": "https://github.com/alibaba/terminal-bench-pro",
}
ARCH = (".zip", ".tar.gz", ".tgz", ".tar", ".tar.zst", ".7z", ".rar")
INFRA = re.compile(r"RateLimit|APIConnection|APIError|BadGateway|BadRequest|ServiceUnavailable|InternalServer|Overloaded|Timeout.*(Connect|Read)|NotFoundError|RuntimeError|Docker|Environment", re.I)
SUSPECT = [
    ("本机路径", re.compile(rb"/Users/[A-Za-z]|/home/(?!agent/|user/|app/|runner/|root/)[a-z][a-z0-9_-]*/|C:\\\\Users")),
    ("疑似密钥", re.compile(rb"sk-[A-Za-z0-9_-]{20,}|AKID[A-Za-z0-9]{16,}|gh[opsu]_[A-Za-z0-9]{20,}|BEGIN [A-Z ]*PRIVATE KEY")),
    ("私有 IP", re.compile(rb"\b(10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+)\b")),
]


def human(n):
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.0f}{u}"
        n /= 1024
    return f"{n:.0f}PB"


def unpack(src, dest):
    src, dest = Path(src), Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    name = src.name.lower()
    if name.endswith(".zip"):
        z = zipfile.ZipFile(src)
        members = z.infolist()
        total = sum(m.file_size for m in members)
        names = [m.filename for m in members]
    elif name.endswith((".tar.gz", ".tgz", ".tar")):
        t = tarfile.open(src)
        members = t.getmembers()
        total = sum(m.size for m in members)
        names = [m.name for m in members]
    else:
        sys.exit(f"不认识的格式：{src.name}（支持 zip、tar.gz、tgz、tar）")
    free = shutil.disk_usage(dest).free
    print(f"{src.name}：{len(names)} 个文件，解压后约 {human(total)}；目标盘剩余 {human(free)}")
    if total > free - 20 * 2**30:
        sys.exit("解压后会让磁盘剩余不到 20 GB，停止。大包放到临时机上看。")
    if total > 30 * 2**30:
        sys.exit("解压后超过 30 GB，按规矩放到临时机上看，不在本机解。")
    bad = [n for n in names if n.startswith("/") or ".." in Path(n).parts]
    if bad:
        sys.exit(f"包里有越界路径，拒绝解压：{bad[:5]}")
    if name.endswith(".zip"):
        for m in members:
            # 中文文件名在旧 zip 里常是 cp437 编码，尽量还原
            fn = m.filename
            if not (m.flag_bits & 0x800):
                try:
                    fn = fn.encode("cp437").decode("utf-8")
                except (UnicodeEncodeError, UnicodeDecodeError):
                    pass
            out = dest / fn
            if m.is_dir():
                out.mkdir(parents=True, exist_ok=True)
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            with z.open(m) as fi, open(out, "wb") as fo:
                shutil.copyfileobj(fi, fo)
    else:
        t.extractall(dest, filter="data")
    nested = [str(p.relative_to(dest)) for p in dest.rglob("*") if p.is_file() and p.name.lower().endswith(ARCH)]
    print(f"已解压到 {dest}")
    if nested:
        print("里面还有压缩包（需要时再用 unpack 解）：")
        for n in nested[:50]:
            print("  " + n)


def find_tasks(root):
    """题目录：有 task.toml、task_card.json，或同时有 instruction.md 和 tests/。"""
    root = Path(root)
    seen = set()
    for p in root.rglob("*"):
        if p.name in ("task.toml", "task_card.json", "task.json") or (p.name == "instruction.md" and (p.parent / "tests").is_dir()):
            d = p.parent
            if any(part in ("trajectories", "validation", "artifacts", "agent", "verifier") for part in d.relative_to(root).parts):
                continue
            seen.add(d)
    # 去掉嵌套（只保留最上层的题目录）
    out = []
    for d in sorted(seen):
        if not any(o in d.parents for o in seen):
            out.append(d)
    return out


def trials(root):
    for r in Path(root).rglob("result.json"):
        try:
            x = json.loads(r.read_text(errors="replace"))
        except ValueError:
            continue
        if isinstance(x, dict) and x.get("trial_name"):
            yield r.parent, x


def scan_suspect(d, limit=40):
    hits = []
    for p in Path(d).rglob("*"):
        if not p.is_file() or p.stat().st_size > 5 * 2**20 or p.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif", ".mp4", ".zip", ".gz", ".tar", ".pdf", ".blend"):
            continue
        try:
            b = p.read_bytes()
        except OSError:
            continue
        for label, rx in SUSPECT:
            m = rx.search(b)
            if m:
                line = b[: m.start()].count(b"\n") + 1
                snip = "" if label == "疑似密钥" else m.group(0)[:60].decode(errors="replace")
                hits.append(f"{label} {p.relative_to(d)}:{line} {snip}")
        if len(hits) >= limit:
            break
    return hits


def inventory(root):
    root = Path(root)
    tasks = find_tasks(root)
    by_task = collections.Counter()
    for d, x in trials(root):
        by_task[x.get("task_name", "").split("/")[-1]] += 1
    res = dict(root=str(root), n_tasks=len(tasks), tasks=[], package_files=[], suspect=[], versions=[])
    for d in tasks:
        files = [str(p.relative_to(d)) for p in d.rglob("*") if p.is_file()]
        has = lambda *pats: any(any(re.search(pt, f, re.I) for pt in pats) for f in files)
        name = d.parent.name if d.name in ("task", "tasks") else d.name
        res["tasks"].append(dict(
            name=name, path=str(d.relative_to(root)), n_files=len(files),
            instruction=has(r"^instruction\.md$", r"task_card\.json$", r"^task\.json$"),
            tests=has(r"^tests/"), solution=has(r"^solution/"), environment=has(r"^environment/", r"Dockerfile"),
            runs_in_package=sum(v for k, v in by_task.items() if k and (k in name or name in k)),
        ))
    top = [p for p in root.rglob("*") if p.is_file() and not any(t in p.parents for t in tasks) and "result.json" not in p.name]
    res["package_files"] = sorted(str(p.relative_to(root)) for p in top if p.suffix.lower() in (".md", ".pdf", ".json", ".csv", ".toml", ".html", ".txt"))[:200]
    res["versions"] = sorted({m.group(0) for p in root.rglob("*") for m in [re.search(r"v\d+\.\d+(\.\d+)?", p.name)] if m})
    res["suspect"] = scan_suspect(root)
    return res


def turns(trial_dir):
    """ATIF 轨迹的 agent 步数：主会话 / 含子代理。子代理步骤靠 extra 里的标记或 agent/ 下其他轨迹文件识别。"""
    main = sub = 0
    found = False
    for tj in Path(trial_dir, "agent").rglob("*.json"):
        try:
            x = json.loads(tj.read_text(errors="replace"))
        except (ValueError, OSError):
            continue
        if not isinstance(x, dict) or "steps" not in x:
            continue
        found = True
        is_sub_file = tj.name != "trajectory.json" or tj.parent.name != "agent"
        for s in x["steps"]:
            if s.get("source") != "agent":
                continue
            ex = json.dumps(s.get("extra") or {})
            if is_sub_file or re.search(r"sidechain\"?: ?true|subagent|parent_tool_use_id\"?: ?\"", ex):
                sub += 1
            else:
                main += 1
    return (main, main + sub) if found else (None, None)


def stats(root):
    per = collections.defaultdict(list)
    for d, x in trials(root):
        task = x.get("task_name", "").split("/")[-1] or "?"
        rw = ((x.get("verifier_result") or {}).get("rewards") or {}).get("reward")
        ex = (x.get("exception_info") or {}).get("exception_type")
        model = ",".join((x.get("agent_result") or {}).get("model_usage", {}) or []) or (x.get("agent_info") or {}).get("model_info", {}).get("name", "")
        m, a = turns(d)
        kind = "ok" if rw is not None and not ex else ("timeout" if ex and "Timeout" in ex and "Agent" in ex else ("infra" if ex and INFRA.search(ex) else ("error" if ex else "ok")))
        per[task].append(dict(trial=str(d.relative_to(root)), model=model, reward=rw, exception=ex, kind=kind, turns_main=m, turns_all=a,
                              started=x.get("started_at"), checksum=x.get("task_checksum")))
    out = {}
    for t, rs in sorted(per.items()):
        valid = [r for r in rs if r["kind"] in ("ok", "timeout")]
        succ = [r for r in valid if (r["reward"] or 0) >= 1]
        st = [r["turns_main"] for r in succ if r["turns_main"] is not None]
        out[t] = dict(
            runs=len(rs), valid=len(valid), success=len(succ), timeout=sum(r["kind"] == "timeout" for r in rs),
            infra=sum(r["kind"] == "infra" for r in rs), other_error=sum(r["kind"] == "error" for r in rs),
            pass_rate=f"{len(succ)}/{len(valid)}", partial=[r["reward"] for r in valid if r["reward"] not in (None, 0, 1, 0.0, 1.0)],
            models=sorted({r["model"] for r in rs}), checksums=sorted({r["checksum"] for r in rs if r["checksum"]}),
            success_turns_main=st, success_turns_all=[r["turns_all"] for r in succ if r["turns_all"] is not None], trials=rs)
    return out


def show_stats(s):
    if not s:
        print("没找到 harbor 格式的运行记录（result.json）。自己读包里的轨迹和记录。")
        return
    print("题目 | 有效/总 | 通过 | 超时 | 基建失败 | 其他报错 | 成功轨迹主会话轮次 | 含子代理 | 模型 | 题目版本数")
    for t, v in s.items():
        print(f"{t} | {v['valid']}/{v['runs']} | {v['pass_rate']} | {v['timeout']} | {v['infra']} | {v['other_error']} | "
              f"{v['success_turns_main'] or '-'} | {v['success_turns_all'] or '-'} | {','.join(v['models'])} | {len(v['checksums'])}")
    print("\n口径：基建失败（API、限流、网关、环境）和其他报错不算有效次数；agent 超时算有效失败，但要单独看是不是时限太短。"
          "题目版本数 > 1 说明这些运行不是同一版题目，不能合在一起算。")


def bench_fetch(arg):
    url = BENCH.get(arg, arg)
    if not url.startswith("https://"):
        sys.exit(f"不认识 {arg}。已知：{', '.join(BENCH)}；或者直接给仓库 URL。")
    cache = HOME / "bench-cache" / url.rstrip("/").split("/")[-1]
    cache.parent.mkdir(exist_ok=True)
    if cache.exists():
        subprocess.run(["git", "-C", str(cache), "pull", "--ff-only", "-q"], check=False)
    else:
        subprocess.run(["git", "clone", "--depth", "1", "-q", url, str(cache)], check=True)
    head = subprocess.run(["git", "-C", str(cache), "log", "-1", "--format=%h %cs %s"], capture_output=True, text=True).stdout.strip()
    print(f"{cache}（{url}，{head}）")
    print("题目数大致：", len(find_tasks(cache)))


def oracle(task, runs):
    harbor = os.environ.get("HARBOR") or shutil.which("harbor")
    if not harbor:
        sys.exit("没找到 harbor（agent.conf 的 HARBOR）")
    out = Path(os.environ.get("SAMPLEQC_OUT", ".")) / "oracle-runs"
    for agent in ("oracle", "nop"):
        r = subprocess.run([harbor, "run", "-p", str(task), "-a", agent, "-k", str(runs), "-n", str(runs), "-o", str(out), "--job-name", f"{Path(task).name}-{agent}", "-y"],
                           capture_output=True, text=True)
        print(f"{agent}：退出码 {r.returncode}")
    show_stats(stats(out))


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        sys.exit(__doc__)
    cmd, rest = a[0], a[1:]
    outf = rest[rest.index("--out") + 1] if "--out" in rest else None
    if cmd == "unpack" and len(rest) >= 2:
        unpack(rest[0], rest[1])
    elif cmd == "inventory" and rest:
        r = inventory(rest[0])
        if outf:
            Path(outf).write_text(json.dumps(r, ensure_ascii=False, indent=1))
        print(f"{r['n_tasks']} 道题；包里的版本号：{', '.join(r['versions']) or '无'}")
        for t in r["tasks"]:
            miss = [k for k in ("instruction", "tests", "solution", "environment") if not t[k]]
            print(f"  {t['name']}：{t['n_files']} 个文件，包里运行记录 {t['runs_in_package']} 次" + (f"，缺 {'、'.join(miss)}" if miss else ""))
        print("题目以外的文档：", "；".join(r["package_files"][:30]) or "无")
        for h in r["suspect"]:
            print("  可疑：" + h)
    elif cmd == "stats" and rest:
        s = stats(rest[0])
        if outf:
            Path(outf).write_text(json.dumps(s, ensure_ascii=False, indent=1))
        show_stats(s)
    elif cmd == "bench-fetch" and rest:
        bench_fetch(rest[0])
    elif cmd == "oracle" and rest:
        oracle(rest[0], int(rest[rest.index("--runs") + 1]) if "--runs" in rest else 2)
    else:
        sys.exit(__doc__)
