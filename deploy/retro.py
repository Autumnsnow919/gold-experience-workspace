#!/usr/bin/env python3
"""每日复盘（大肥鱼、白金之星等同一套部署的 agent 通用）：回看当天的工单，写复盘文档，把改进写进自己的技能。

  dafeiyu-retro facts [--hours 24]      只收集当天数据，打印给人看
  dafeiyu-retro run [--hours 24] [--dry-run]
      收集数据 → 让大肥鱼（DSH 无界面会话）分析、写飞书复盘文档、在仓库副本里改技能
      → 本脚本检查改动：只动 skills/*.md 的直接生效（提交、推送、重载技能）；动了 prompts/ 或别的文件的开 PR 等负责人
      → 把摘要和文档链接私聊发给负责人。--dry-run 只做到生成改动，不提交、不发消息。
  dafeiyu-retro due                     现在该不该跑（到了 RETRO_AT 且今天还没跑过），该跑退出码 0
  dafeiyu-retro loop-tick               后台循环里调用：到点就在后台跑一次 run

结果在 <部署目录>/state/retro/<日期>/：facts.md、summary.txt、session.log、done。
"""
import argparse
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "deploy"))
import agentconf  # noqa: E402
import rehearse  # noqa: E402  复用拼提示词、技能目录、DSH 配置

CONF = agentconf.load()
BASE = ROOT.parent
STATE = BASE / "state"
DB = STATE / "orchestrator.sqlite"
SH = timezone(timedelta(hours=8))
LARK = os.path.expanduser("~/.local/bin/lark-bot")
GH = ["/opt/gh/bin/gh"]
GH_ENV = dict(os.environ, GH_CONFIG_DIR=os.path.expanduser("~/.config/gh-agent"))
PUSH = ["git", "-c", "credential.helper=", "-c",
        f"credential.https://github.com.helper=!GH_CONFIG_DIR={os.path.expanduser('~/.config/gh-agent')} /opt/gh/bin/gh auth git-credential"]
AGENT = CONF.get("AGENT_NAME") or "大肥鱼"
OWNERS = [CONF["OWNER_OPEN_ID"], *[c["id"] for c in getattr(agentconf, "co_owners", lambda conf: [])(CONF)],
          *[x.strip() for x in (CONF.get("RETRO_DM_OPEN_IDS") or "").split(",") if x.strip()]]
OWNERS = list(dict.fromkeys(OWNERS))   # 去重，保持顺序
RETRO_AT = CONF.get("RETRO_AT") or "23:30"


def iso(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def bj(dt):
    return dt.astimezone(SH).strftime("%m-%d %H:%M") if dt else "?"


def mins(a, b):
    return round((b - a).total_seconds() / 60, 1) if a and b else None


def collect(hours=24):
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    triggers = {i: json.loads(v) for i, v, _ in c.execute("select id, value, at from trigger where at >= ?", ((since - timedelta(days=3)).isoformat(),))}
    try:
        allowed = rehearse.api("settings")["blocks"]["policy"]["value"]["sources"]["feishu"]["allowed"]
        names = {x["id"]: x.get("name") or x["id"] for x in allowed}
        names.update({b["id"]: b["name"] for b in rehearse.api("settings")["blocks"]["policy"]["value"]["sources"]["feishu"].get("bots", [])})
    except Exception:
        names = {}
    who = lambda actor: names.get((actor or {}).get("id")) or (actor or {}).get("name") or (actor or {}).get("id")
    tickets = []
    for (v,) in c.execute("select value from ticket"):
        t = json.loads(v)
        created, updated = iso(t.get("createdAt")), iso(t.get("updatedAt"))
        ended = iso((t.get("ended") or {}).get("at"))
        if not ((created and created >= since) or (ended and ended >= since) or (updated and updated >= since)):
            continue
        origin = triggers.get((t.get("origin") or {}).get("triggerId")) or {}
        # 移交后不把私聊内容带入面向负责人的复盘。
        def direct(event):
            return event.get("addressed") == "direct" or str((event.get("meta") or {}).get("direct")).lower() == "true"
        if (direct(origin) or any(str((ch.get("address") or {}).get("direct")).lower() == "true" for ch in t.get("channels") or [])
                or any(direct(triggers.get(item.get("triggerId")) or {}) for item in t.get("inputs") or [])):
            continue
        o_at = iso(origin.get("at"))
        asg = t.get("assignments") or []
        last = next((a.get("report") for a in reversed(asg) if a.get("report")), None) or {}
        followups = []
        for inp in t.get("inputs") or []:
            tr = triggers.get(inp.get("triggerId"))
            if inp.get("kind") == "trigger" and tr and tr.get("human"):
                followups.append({"at": bj(iso(tr.get("at"))), "who": who(tr.get("actor")),
                                  "text": (tr.get("text") or "")[:300]})
        workdir = next(iter(STATE.glob(f"work/*-{t['id'][:12]}")), None)
        says = {}
        if workdir and (workdir / ".dafeiyu-say.jsonl").exists():
            for line in (workdir / ".dafeiyu-say.jsonl").read_text().splitlines():
                try:
                    k = json.loads(line).get("kind"); says[k] = says.get(k, 0) + 1
                except ValueError:
                    pass
        tickets.append({
            "id": t["id"][:8], "title": t.get("title"),
            "from": who(origin.get("actor")),
            "bot_request": origin.get("human") is False,
            "asked": (origin.get("text") or "")[:300], "asked_at": bj(o_at),
            "accept_min": mins(o_at, created), "ended_at": bj(ended), "outcome": (t.get("ended") or {}).get("outcome"),
            "total_min": mins(o_at, ended), "assignments": len(asg), "last_report": last.get("state"),
            "last_summary": (last.get("summary") or "")[:600], "followups": followups, "said": says,
        })
    bots = {}
    for tr in triggers.values():
        at = iso(tr.get("at"))
        if at and at >= since and tr.get("human") is False and (tr.get("meta") or {}).get("mentioned"):
            k = who(tr.get("actor")); bots[k] = bots.get(k, 0) + 1
    tickets.sort(key=lambda x: x["asked_at"])
    return {"since": bj(since), "until": bj(datetime.now(timezone.utc)), "tickets": tickets, "bot_mentions": bots}


def facts_md(f):
    ts = f["tickets"]
    done = [t for t in ts if t["outcome"] == "completed" or t["last_report"] == "ready"]
    lines = [f"# {AGENT}当天工作数据（{f['since']} 到 {f['until']}，北京时间）", "",
             f"工单 {len(ts)} 件：交付 {len(done)}、卡住 {sum(t['last_report'] == 'blocked' for t in ts)}、"
             f"失败 {sum(t['last_report'] == 'failed' for t in ts)}、放弃 {sum(t['last_report'] == 'dropped' for t in ts)}、"
             f"其他 {len(ts) - len(done) - sum(t['last_report'] in ('blocked', 'failed', 'dropped') for t in ts)}；"
             f"中途收到人的追加消息 {sum(len(t['followups']) for t in ts)} 条；被机器人 @ {sum(f['bot_mentions'].values())} 次。", ""]
    for t in ts:
        lines += [f"## {t['id']} {t['title']}",
                  f"- 谁提的：{t['from']}{'（机器人）' if t['bot_request'] else ''}，{t['asked_at']}；接单用时 {t['accept_min']} 分钟；"
                  f"到结束 {t['total_min']} 分钟；结局 {t['outcome'] or '未结束'}，最后报告 {t['last_report']}；分配 {t['assignments']} 次；"
                  f"过程中发言 {t['said'] or '无'}",
                  f"- 原话：{t['asked']}"]
        for fu in t["followups"]:
            lines.append(f"- 追加（{fu['at']} {fu['who']}）：{fu['text']}")
        lines += [f"- 最后报告摘要：{t['last_summary']}", ""]
    return "\n".join(lines)


TASK = """你是{agent}，现在做{date}的每日复盘（不是在处理工单，没有 orchestrator_* 工具，也不需要汇报给主会话）。当天数据在 ./facts.md，你的技能和规则的副本在 ./repo（skills/ 和 prompts/）。

要做的：
1. 复盘只处理团队业务，不包含私聊、私人资料、密钥或个人账号，不开启链接分享。读 facts.md，逐件看：哪些做得好；哪些慢了（接单、开工计划、进度是否按 Communication 的节奏）；哪些被人纠正、追问、返工（看「追加」）；哪些失败、卡住，原因是什么（规则不清、技能缺、资源或权限不够、模型或外部故障）；和别的 agent 的委托是否顺畅、路由表是否准。需要时可以只读查群聊记录和工单目录 {state}/work/ 核实。
2. 写一份飞书复盘文档，标题「{agent}每日复盘（{date}）」，按 dsh-superagent-feishu-docs：总览（当天数字一张表、三条最重要的发现、改了什么）→ 分述（做得好的、问题和原因、改进）→ 需要人做的（资源、权限、路由或黄页更正，点名到人）。数字配表，有分布的画图{chart}。建好后执行：
   lark-cli api POST /open-apis/drive/v1/permissions/<token>/members/transfer_owner --params '{{"type":"docx","need_notification":"false","remove_old_owner":"false","stay_put":"true","old_owner_perm":"full_access"}}' --data '{{"member_type":"openid","member_id":"{owner}"}}' --as bot
{co}
3. 把能落到规则上的改进直接改进 ./repo 里的技能文件（skills/*.md）：写成具体可执行的做法（什么情况下、做什么、怎么检查），不写空话；只改和当天问题有关的地方，不重写无关内容，不改动 {{{{占位符}}}}。涉及权限、范围、花钱、对外承诺的规矩，或要改 prompts/ 的，不要直接改，写进文档的「需要负责人同意的改动」一节，并把建议的改法写清。当天没有值得改的就不改。
4. 最后写 ./summary.txt（纯文本，不超过 12 行）：第一行「{agent}每日复盘（{date}）」，接着当天数字一行、三条最重要的发现、改了哪些技能（每条一行说改了什么）、需要谁做什么、文档链接。
不要发飞书消息（摘要由脚本发），不要 git 提交（脚本会检查 ./repo 的改动并处理）。
"""


def run(hours, dry):
    date = datetime.now(SH).strftime("%Y-%m-%d")
    d = STATE / "retro" / date
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    f = collect(hours)
    (d / "facts.json").write_text(json.dumps(f, ensure_ascii=False, indent=1))
    (d / "facts.md").write_text(facts_md(f))
    subprocess.run(f"git -C {ROOT} archive HEAD skills prompts | tar -x -C {d} --one-top-level=repo", shell=True, check=True)
    base = d / "base"
    shutil.copytree(d / "repo", base)
    prompts = rehearse.api("prompts")
    rehearse.ensure_profile()
    skills = rehearse.skills_dir(prompts, str(d / ".skills"))
    co = "\n".join(f"   lark-cli drive +member-add --token <文档链接> --member-type openid --member-id {o} --perm full_access --yes" for o in OWNERS[1:])
    chart = "（用 dafeiyu-chart）" if (ROOT / "bin" / "dafeiyu-chart").exists() else "（Python matplotlib，中文字体）"
    task = TASK.format(agent=AGENT, date=date, state=STATE, owner=OWNERS[0], co=co, chart=chart)
    env = rehearse.env_base()
    env.update(REHEARSAL_PROMPT=rehearse.compose(prompts, "worker").replace("{{", "{ {"), REHEARSAL_SKILLS=skills,
               DSH_PERMISSION_MODE="workspace-write", DSH_SUPERAGENT_DIR=str(d), PATH=f"{ROOT / 'bin'}:{env['PATH']}")
    t0 = time.time()
    p = subprocess.run(["dsh", rehearse.PROFILE, "--json", "-"], input=task, text=True, capture_output=True, cwd=d, env=env, timeout=3600)
    (d / "session.log").write_text(p.stdout[-200000:] + "\n--- stderr ---\n" + p.stderr[-20000:])
    changed = changes(base, d / "repo")
    summary = (d / "summary.txt").read_text().strip() if (d / "summary.txt").exists() else f"{AGENT}每日复盘（{date}）：会话没有写出摘要，见 {d}/session.log"
    print(f"复盘会话用时 {round((time.time() - t0) / 60)} 分钟；改动文件：{', '.join(changed) or '无'}")
    if dry:
        print(summary); return
    applied = apply(d, date, changed)
    msg = summary + ("\n\n" + applied if applied else "")
    for o in OWNERS:
        subprocess.run([LARK, "im", "+messages-send", "--user-id", o, "--text", msg], capture_output=True, text=True, timeout=60)
    (d / "done").write_text(datetime.now(SH).isoformat())
    print(msg)


def changes(a, b):
    out = []
    for p in sorted(set(x.relative_to(b) for x in b.rglob("*") if x.is_file()) | set(x.relative_to(a) for x in a.rglob("*") if x.is_file())):
        x, y = a / p, b / p
        if not x.exists() or not y.exists() or x.read_bytes() != y.read_bytes():
            out.append(str(p))
    return out


def apply(d, date, changed):
    if not changed:
        return "技能：今天没有改动。"
    risky = [c for c in changed if not re.fullmatch(r"skills/[\w-]+\.md", c) or not (d / "repo" / c).exists()]
    branch = f"retro/{date}"
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True)
    if git("status", "--porcelain").stdout.strip():
        return "技能改动没有生效：本机仓库有没提交的改动，复盘结果留在 " + str(d / "repo") + "，请负责人处理。"
    # 复盘期间这些文件在仓库里被改过（有人提交了新版本），就不直接覆盖，改走 PR。
    for c in changed:
        cur = ROOT / c
        if (d / "base" / c).exists() and (not cur.exists() or cur.read_bytes() != (d / "base" / c).read_bytes()):
            risky.append(c)
    git("checkout", "-q", "-B", branch, "main")
    for c in changed:
        src, dst = d / "repo" / c, ROOT / c
        if src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True); shutil.copy(src, dst)
        elif dst.exists():
            dst.unlink()
    git("add", "-A", "skills", "prompts")
    git("commit", "-q", "-m", f"每日复盘 {date}：{', '.join(changed)}\n\n见 {d}/summary.txt")
    if not risky:
        git("checkout", "-q", "main"); git("merge", "-q", "--ff-only", branch); git("branch", "-q", "-D", branch)
        subprocess.run([*PUSH, "-C", str(ROOT), "push", "-q", "origin", "main"], capture_output=True)
        r = subprocess.run(["python3", str(ROOT / "deploy/configure.py"), "--only", "prompts"], capture_output=True, text=True)
        return f"技能改动已生效（{', '.join(changed)}）：" + (r.stdout.strip().splitlines() or ["已重载"])[-1]
    subprocess.run([*PUSH, "-C", str(ROOT), "push", "-q", "-u", "origin", branch], capture_output=True)
    pr = subprocess.run([*GH, "pr", "create", "--repo", CONF.get("GITHUB_REPO", ""), "--head", branch, "--base", "main",
                         "--title", f"每日复盘 {date}：规则改动等负责人同意",
                         "--body", "This is by an automated agent, not a human.\n\n" + (d / "summary.txt").read_text()[:3000] if (d / "summary.txt").exists() else "见复盘文档"],
                        capture_output=True, text=True, env=GH_ENV)
    git("checkout", "-q", "main")
    return f"改到了核心规则（{', '.join(risky)}），没有直接生效，开了 PR 等你同意：{pr.stdout.strip() or pr.stderr.strip()[-200:]}"


def due():
    now = datetime.now(SH)
    h, m = map(int, RETRO_AT.split(":"))
    d = STATE / "retro" / now.strftime("%Y-%m-%d")
    return now.hour * 60 + now.minute >= h * 60 + m and not (d / "done").exists() and not (STATE / "retro" / ".running").exists()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["facts", "run", "due", "loop-tick"])
    ap.add_argument("--hours", type=int, default=24)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.cmd == "facts":
        print(facts_md(collect(a.hours)))
    elif a.cmd == "due":
        sys.exit(0 if due() else 1)
    elif a.cmd == "loop-tick":
        if due():
            (STATE / "retro").mkdir(parents=True, exist_ok=True)
            subprocess.Popen(f"touch {STATE}/retro/.running; python3 {__file__} run >> {STATE}/retro/retro.log 2>&1; rm -f {STATE}/retro/.running",
                             shell=True, start_new_session=True)
    else:
        run(a.hours, a.dry_run)


if __name__ == "__main__":
    main()
