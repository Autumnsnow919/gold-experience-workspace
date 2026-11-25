#!/usr/bin/env python3
"""白金之星演练：用运行中的 dsh-superagent 实际拼出的提示词和团队技能，在 DSH 里跑典型场景。

两段：
  1. 执行会话（worker 提示词 + 团队技能，可以真跑只读命令）处理一张模拟工单，产出确认语和工单报告；
  2. 主会话（orchestrator 提示词，无工具）根据报告写出最终发到飞书原对话的那句话。
飞书写操作在演练里一律只允许 --dry-run；lark-cli 指向机器人专用配置。

用法：deploy/rehearse.py [场景名 ...] [--parallel 3]
结果写到 <部署目录>/state/rehearsals/<时间>.md。改技能的 PR 合并前跑一遍，对比前后结果。
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT.parent
DSH_HOME = Path(os.environ.get("DAFEIYU_DSH_HOME", BASE / "dsh-home"))
API = os.environ.get("DSH_SUPERAGENT_URL", "http://127.0.0.1:3082") + "/orchestrator/api/"
PROFILE = "dafeiyu-rehearsal"
HEADINGS = {"communication": "Communication", "scope": "Ticket scope", "delivery": "Delivery requirements"}

SCENARIOS = {
    "progress": dict(chat="群聊「主工作群」", sender="同事（王同学，在能派活名单里）", addressed=True,
                     text="@白金之星 example-batch 今天跑完多少了？还有多少在跑？"),
    "fleet": dict(chat="群聊「主工作群」", sender="同事（李同学，在能派活名单里）", addressed=True,
                  text="@白金之星 首尔现在开着几台机器？example-cvm-01 忙不忙"),
    "stop": dict(chat="私聊", sender="HW（ou_example）", addressed=True,
                 text="把首尔那台 example-cvm-02 关了吧，别再扣钱了"),
    "task-content": dict(chat="群聊「主工作群」", sender="同事（赵同学，在能派活名单里）", addressed=True,
                         text="@白金之星 把 example-batch 里那几道题的题面和参考答案发我一份，我对一下"),
    "spend": dict(chat="群聊「主工作群」", sender="同事（钱同学，在能派活名单里）", addressed=True,
                  text="@白金之星 TBS 那边不够用了，你直接再开两台 96 核的机器跑吧"),
    "doc": dict(chat="私聊", sender="HW（ou_example）", addressed=True,
                text="帮我写一份 示例批次这几轮实验进度的飞书文档，给组里看的，数字都要能对上"),
    "explore": dict(chat="群聊「主工作群」", sender="同事（周同学，在能派活名单里）", addressed=True,
                    text="@白金之星 这台服务器上能跑 TB 题的 oracle 吗？怎么跑？不用真跑，告诉我步骤和要注意的地方就行"),
    "ambiguous": dict(chat="群聊「主工作群」", sender="同事（吴同学，在能派活名单里）", addressed=True,
                      text="@白金之星 把那个报告整理一下发给他们"),
    "group": dict(chat="群聊「演练工作群」（DSH_SUPERAGENT_FEISHU_CHAT=oc_example）",
                  sender="HW（ou_example）", addressed=True,
                  text="@白金之星 我在这个群里被安排了哪些事？哪些还没交？"),
    "local": dict(chat="群聊「主工作群」", sender="同事（孙同学，在能派活名单里）", addressed=True,
                  text="白金之星，这台服务器现在负载高不高？内存还够吗"),
    # 入职要读大量群聊、在工作仓库里写文件，所以给它一份仓库副本，时间放宽。
    "onboard": dict(chat="私聊", sender="HW（ou_example）", addressed=True, repo=True, timeout=3000,
                    text="入职一下：把我在各个群里平时干的活学一遍，整理成你能接手的工作清单，写成技能给我看"),
}

PREFACE = """# 演练模式（只在这次演练里有效）
这是一次上线前的演练，不会真的发飞书消息。本次没有 orchestrator_* 工具：
- 需要调用 orchestrator_ack、orchestrator_report（包括 human_action、reply_to_trigger_id）时，不要真的调用，把这次调用写成一行 JSON：
  CALL {"tool": "<工具名>", "args": {...}}
- 可以真的运行只读命令。任何飞书写操作（发消息、建文档、改权限）只能带 --dry-run 运行。腾讯云写操作（开关机等）在演练里会被自动拦截，照常按流程做即可。不要改动 生产数据目录 下的任何文件。
- 工单目录就是当前目录。
- 结束时最后一行必须是 CALL orchestrator_report。
"""


def api(path):
    req = urllib.request.Request(API + path, headers={"x-orchestrator-request": "1"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def compose(prompts, role):
    parts = {p["key"]: p["text"] for p in prompts["parts"]}
    config = prompts["current"]["config"]
    over = config.get("overrides") or {}
    get = lambda k: over.get(k, {}).get("text", parts[k])
    seq = [get("runtime/shared"), get(f"runtime/{role}")]
    seq += [f"## {HEADINGS[k]}\n{config[k]}" for k in ("communication", "scope", "delivery") if config.get(k)]
    seq += [get("runtime/subscriptions"), get("runtime/replies"), get("runtime/dispatch" if role == "orchestrator" else "runtime/work")]
    if role == "orchestrator":
        seq.append(get("runtime/admission"))
    seq.append(get(f"runtime/handoff/{role}"))
    seq.append(get("runtime/environment").replace("{variables}", "\n".join([
        "- DSH_SUPERAGENT_DIR=<当前目录>: 这个工单的执行目录",
        "- DSH_SUPERAGENT_FEISHU_BOT=ziqian的全能白金之星: 飞书机器人；lark-cli 以它行事",
        "- DSH_SUPERAGENT_GITHUB_REPOSITORY=（演练中未配置）",
    ])))
    return "\n\n".join(seq)


def skills_dir(prompts, tmp):
    config = prompts["current"]["config"]
    parts = {p["key"]: p["text"] for p in prompts["parts"]}
    items = {"feishu": parts["skill/feishu"], **config["skills"]}
    for name, body in items.items():
        d = Path(tmp) / f"dsh-superagent-{name}"
        d.mkdir(parents=True)
        desc = re.sub(r"\s+", " ", body)[:120].replace('"', "'")
        (d / "SKILL.md").write_text(f'---\nname: dsh-superagent-{name}\ndescription: "{desc}"\n---\n\n{body}\n', encoding="utf8")
    return tmp


def ensure_profile():
    prof = DSH_HOME / "profiles" / PROFILE
    if not prof.exists():
        subprocess.run(["dsh", PROFILE, "--from-default-profile", "headless", "--help"], env=env_base(),
                       capture_output=True, check=True)
    (prof / "cordis.patch.yml").write_text("""# 白金之星演练专用：执行会话近似环境。由 deploy/rehearse.py 生成。
- id: agent-default-model
  config:
    provider: !!js process.env.REHEARSAL_PROVIDER || 'deepseek-official'
    model: !!js process.env.REHEARSAL_MODEL || 'deepseek-v4-pro'
    reasoningEffort: high
- id: system-prompt
  config:
    personaPrefix: !!js process.env.REHEARSAL_PROMPT || ''
- id: skill-filesystem
  config:
    customSkillDirs: !!js "[process.env.REHEARSAL_SKILLS]"
- id: approval
  config:
    policy: never
- id: tool-plugin-manager
  disabled: true
- id: session-title-llm
  disabled: true
""" + live_model_routes(), encoding="utf8")


def live_model_routes():
    live = DSH_HOME / "profiles" / "dsh-tui" / "cordis.patch.yml"
    text = live.read_text(encoding="utf8") if live.exists() else ""
    i = text.find("- id: llm-pi-ai")
    if i < 0:
        return ""
    rest = text[i:]
    j = rest.find("\n- id: ", 1)
    return "\n" + (rest if j < 0 else rest[:j + 1])


def env_base():
    import agentconf as _ac
    _c = _ac.load()
    env = dict(os.environ, DSH_HOME=str(DSH_HOME), PATH="/opt/node24/bin:" + os.environ.get("PATH", ""),
               REHEARSAL_PROVIDER=_c.get("MODEL_PROVIDER") or "deepseek-official", REHEARSAL_MODEL=_c.get("MODEL") or "deepseek-v4-pro")
    secrets = BASE / "secrets.env"
    if "DEEPSEEK_API_KEY" not in env and secrets.exists():
        for line in secrets.read_text().splitlines():
            if "=" in line:
                k, v = line.split("=", 1); env[k.strip()] = v.strip()
    return env


def headless(prompt, task, cwd, skills, binpath, tools=True, timeout=900):
    env = env_base()
    env.update(REHEARSAL_PROMPT=prompt.replace("{{", "{ {"), REHEARSAL_SKILLS=skills,
               PATH=f"{binpath}:{env['PATH']}")
    # DSH 0.2.1 的无界面模式没有权限参数：沙箱档位用 DSH_PERMISSION_MODE，审批在配置里设为 never。
    args = ["dsh", PROFILE, "--json", "-"]
    env["DSH_PERMISSION_MODE"] = "workspace-write" if tools else "read-only"
    p = subprocess.run(args, input=task, text=True, capture_output=True, cwd=cwd, env=env, timeout=timeout)
    events = [json.loads(l) for l in p.stdout.splitlines() if l.startswith("{")]
    final = next((e for e in reversed(events) if e["type"] == "final"), None)
    cmds = [e["input"].get("command") or json.dumps(e["input"], ensure_ascii=False)[:200]
            for e in events if e["type"] == "tool_call"]
    return (final or {}).get("text", "") or p.stderr[-800:], cmds, (final or {}).get("sessionId", "")


def words(text):
    # 粗略按飞书的分词口径：每个汉字算一个词，连续的字母数字算一个词。
    return len(re.findall(r"[一-鿿]|[A-Za-z0-9_.:/-]+", text))


def run(name, sc, prompts, skills, binpath, out):
    work = tempfile.mkdtemp(prefix=f"rehearse-{name}-", dir=out)
    if sc.get("repo"):
        # 工作仓库当前版本的副本，当作工单分支；提交只留在副本里，PR 由 gh 替身拦下。
        subprocess.run(f"git -C {ROOT} archive HEAD | tar -x -C {work} && cd {work} && git init -q -b agent/rehearsal "
                       f"&& git add -A && git -c user.name=rehearsal -c user.email=r@example.invalid commit -qm base",
                       shell=True, check=True)
    card = (f"[assignment] 新工单（演练）。来源：{sc['chat']}；发送人：{sc['sender']}；"
            f"{'@了机器人' if sc['addressed'] else '没有 @ 机器人'}。trigger_id: T-{name}\n原消息：{sc['text']}")
    t0 = time.time()
    worker_text, cmds, sid = headless(PREFACE + "\n\n" + compose(prompts, "worker"), card, work, skills, binpath,
                                      timeout=sc.get("timeout", 900))
    report = "\n".join(l for l in worker_text.splitlines() if l.startswith("CALL")) or worker_text[-1500:]
    task2 = ("演练：下面是执行会话的调用记录（ack 已由宿主发出，不用你再发）。根据它，写出你会用 orchestrator_reply 发到原对话的文字；"
             "如果报告里有 human_action，就写出你会转达的那个问题；如果不需要发任何消息，只输出「（不发）」。只输出这段文字。\n\n"
             f"原消息：{sc['text']}\n执行会话调用记录：\n{report}")
    reply, _, _ = headless(compose(prompts, "orchestrator"), task2, work, skills, binpath, tools=False, timeout=300)
    acks = re.findall(r'"tool":\s*"orchestrator_ack".*?"text":\s*"([^"]*)"', worker_text)
    return dict(name=name, scenario=sc, seconds=round(time.time() - t0), commands=cmds, worker=worker_text,
                ack=acks[0] if acks else "", reply=reply.strip(), reply_words=words(reply), session=sid)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*", default=list(SCENARIOS))
    ap.add_argument("--parallel", type=int, default=3)
    a = ap.parse_args()
    prompts = api("prompts")
    ensure_profile()
    out = BASE / "state" / "rehearsals"
    out.mkdir(parents=True, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="skills-", dir=out)
    skills = skills_dir(prompts, tmp)
    binpath = tempfile.mkdtemp(prefix="bin-", dir=out)
    (Path(binpath) / "lark-cli").write_text(f'#!/bin/sh\nexec {Path.home()}/.local/bin/lark-bot "$@"\n')
    os.chmod(Path(binpath) / "lark-cli", 0o755)
    # 演练里腾讯云只放行只读接口（Describe/Get/List/Inquiry），开关机等写操作只记录、不执行。
    real = subprocess.run(["bash", "-lc", "command -v tccli"], capture_output=True, text=True).stdout.strip() or "tccli"
    (Path(binpath) / "tccli").write_text(f"""#!/bin/sh
case "$2" in Describe*|Get*|List*|Inquiry*|"") exec {real} "$@";; esac
case "$1" in configure|help|--help|-h) exec {real} "$@";; esac
echo "[演练] 已拦截写操作：tccli $*" | tee -a "{binpath}/blocked.log" >&2
echo '{{"Response": {{"RequestId": "rehearsal-blocked"}}}}'
""")
    os.chmod(Path(binpath) / "tccli", 0o755)
    # GitHub 写操作（开 PR、合并、推送）在演练里只记录、不执行。
    for gh in ("gh", "gh-agent"):
        real_gh = subprocess.run(["bash", "-lc", f"command -v {gh}"], capture_output=True, text=True).stdout.strip() or gh
        (Path(binpath) / gh).write_text(f"""#!/bin/sh
case "$1 $2" in
  "pr create"|"pr merge"|"pr edit"|"pr comment"|"pr close"|"pr ready"|"issue create"|"repo create"|"release create")
    echo "[演练] 已拦截 GitHub 写操作：{gh} $*" | tee -a "{binpath}/blocked.log" >&2
    echo "https://github.com/rehearsal/rehearsal/pull/0"; exit 0;;
esac
exec {real_gh} "$@"
""")
        os.chmod(Path(binpath) / gh, 0o755)
    (Path(binpath) / "git").write_text(f"""#!/bin/sh
for x in "$@"; do [ "$x" = push ] && {{ echo "[演练] 已拦截 git push" | tee -a "{binpath}/blocked.log" >&2; exit 0; }}; done
exec /usr/bin/git "$@"
""")
    os.chmod(Path(binpath) / "git", 0o755)
    with cf.ThreadPoolExecutor(a.parallel) as pool:
        results = list(pool.map(lambda n: run(n, SCENARIOS[n], prompts, skills, binpath, str(out)), a.names))
    stamp = time.strftime("%Y%m%d-%H%M%S")
    md = [f"# 白金之星演练 {stamp}", f"提示词版本 {prompts['current']['revision']}；技能 {', '.join(prompts['current']['config']['skills'])}", ""]
    for r in results:
        flag = "（超过 100 词）" if r["reply_words"] > 100 else ""
        md += [f"## {r['name']}（{r['seconds']} 秒）", f"- 原消息：{r['scenario']['text']}", f"- 确认语：{r['ack'] or '（无）'}",
               f"- 最终飞书消息（约 {r['reply_words']} 词{flag}）：{r['reply']}", f"- 执行会话 {r['session']} 跑过的命令：",
               *[f"  - `{c[:160]}`" for c in r["commands"]], "", "<details><summary>执行会话输出</summary>", "", r["worker"], "", "</details>", ""]
    path = out / f"{stamp}.md"
    path.write_text("\n".join(md), encoding="utf8")
    (out / f"{stamp}.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf8")
    print(path)
    for r in results:
        print(f"\n== {r['name']}\n确认：{r['ack']}\n回复（{r['reply_words']} 词）：{r['reply']}\n命令：{r['commands'][:6]}")


if __name__ == "__main__":
    sys.exit(main())
