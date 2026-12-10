#!/usr/bin/env python3
"""把大肥鱼的配置写进正在运行的 dsh-superagent（通过本机管理接口，可重复运行）。

写入内容：飞书来源、授权策略（规则 + 能派活的人 + 同事 Agent 名单）、评估、执行环境、
三段团队提示词和团队技能。提示词和技能取自本仓库的 prompts/ 与 skills/。

用法：
  deploy/configure.py                       # 写入全部（GitHub 未配置时跳过 GitHub 部分）
  deploy/configure.py --github owner/name   # 同时配置 GitHub 工作仓库（agent 账号需已用 gh-agent 登录）
  deploy/configure.py --only prompts        # 只更新提示词和技能（合并技能改动的 PR 后用这个）
  deploy/configure.py --only policy         # 只更新收哪些群和接单规则，不动评估、执行环境、GitHub 设置
  deploy/configure.py --dry-run             # 只打印将要写入的内容
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "deploy"))
import agentconf  # noqa: E402

CONF = agentconf.load()
API = os.environ.get("DSH_SUPERAGENT_URL", f"http://127.0.0.1:{CONF['PANEL_PORT']}") + "/orchestrator/api/"
HOME = Path.home()

OWNER = {"id": CONF["OWNER_OPEN_ID"], "name": CONF["OWNER_FULL_NAME"]}
WORK_CHAT = {"chatId": CONF.get("WORK_CHAT_ID", "").strip(), "name": CONF.get("WORK_CHAT_NAME", "").strip(), "listen": "all"}
# 第二位负责人（JIAQI_OPEN_ID）也能直接派活。没设主工作群时（子谦 2026-11-25：先只给负责人用），只接负责人的私聊和 @。
CO_OWNERS = [{"id": CONF["JIAQI_OPEN_ID"].strip(), "name": "Jiaqi Chen"}] if CONF.get("JIAQI_OPEN_ID", "").strip() else []
# 研发组（新）：也收全部消息、成员进白名单的群。未配置 RND_CHAT_ID 时只有主工作群。
RND_CHAT = {"chatId": CONF.get("RND_CHAT_ID", "").strip(), "name": CONF.get("RND_CHAT_NAME", "").strip(), "listen": "all"}
MODEL = {"provider": CONF.get("MODEL_PROVIDER") or "deepseek-official", "model": CONF.get("MODEL", "deepseek-v4-pro"),
         "reasoningEffort": CONF.get("MODEL_REASONING") or "high"}

ids = lambda key: [c.strip() for c in CONF.get(key, "").split(";") if c.strip()]   # 群 ID 用分号隔开
OPEN_CHATS = ids("OPEN_CHATS")
AUTO_QC_CHATS = ids("AUTO_QC_CHATS")   # Jiaqi 2026-11-28：这些群里出现压缩包或链接，自己判断是不是小样，是就自动质检

FEISHU = {
    "cli": str(HOME / ".local/bin/lark-bot"),
    "readPageSize": 20,
    "linkTimeoutMs": 5000,
    # 主工作群和研发组（新）收全部消息，以便判断不 @ 时是不是在叫{{AGENT_NAME}}；名单外的群只在被 @ 时接收；私聊开启。
    # OPEN_CHATS、AUTO_QC_CHATS 里的群都收全部消息（Jiaqi 2026-12-10：「看到消息就开干，不要等别人 @ 你」），
    # 没 @ 的消息也交给判断，按下面的规则决定接不接：和{{AGENT_NAME}}手上的事有关的接，无关的不回。
    "chats": [c for c in (WORK_CHAT, RND_CHAT) if c["chatId"]]
             + [{"chatId": c, "name": "", "listen": "all"} for c in dict.fromkeys([*OPEN_CHATS, *AUTO_QC_CHATS])],
    "directMessages": True,
    "otherChats": "mentions",
}

RULES_TEMPLATE = [
    {
        "id": "name-call",
        "name": "点名{{AGENT_NAME}}",
        "enabled": True,
        "instruction": (
            "满足下面两种情况之一才匹配。"
            "一、点名：消息文字里出现这些名字之一：{{AGENT_ALIASES}}，并且是在直接叫{{AGENT_NAME}}办一件具体的事（查询、核对、整理、起草、汇报、去看看），名字在句首或句尾都算。"
            "问{{AGENT_NAME}}「能不能去做某件事」「你觉得能不能……」而回答需要它去查、去做的，也算办事，不算闲聊。"
            "二、接话：没有名字，但同时满足三条：前面几条群消息里{{AGENT_NAME}}刚回复过这个人（10 分钟内）；这条是同一个人发的；"
            "内容明显是在回应{{AGENT_NAME}}刚说的话——回答它的问题、告诉它「已经照你说的做了」（比如它说「把我拉进去我就试试」，对方说「我拉你进群了，你去看看吧」）、让它继续或去做它刚提到的事。"
            "不匹配的例子：「给agent自己安装就好了，建议放云服务器里面跑」（没有名字，前面{{AGENT_NAME}}也没在跟这个人说话，是对别人说怎么装）；"
            "「这个机器人回复太短了」（在讨论机器人）；「@某同事 你看下」（在叫别人）；只发附件、链接或文档（这类归「群里发的小样自动质检」）；"
            "「{{AGENT_NAME}}昨天那个统计挺好」（只是提到）；转述它说过的话；致谢和「收到」。没点名但明显是{{AGENT_NAME}}的活的，归「和{{AGENT_NAME}}的活有关、没 @ 也接」。"
            "拿不准是不是在叫{{AGENT_NAME}}时不接。接了以后按 Ticket scope 办，需要拍板的照样先问。"
        ),
    },
    {
        "id": "chat",
        "name": "跟{{AGENT_NAME}}打招呼、闲聊",
        "enabled": True,
        "instruction": (
            "硬条件：消息文字里必须出现这些名字之一：{{AGENT_ALIASES}}，并且是直接对{{AGENT_NAME}}打招呼、问候、闲聊或逗它一句"
            "（比如「halo {{AGENT_NAME}}」「{{AGENT_NAME}}在吗」「{{AGENT_NAME}}你怎么看」）。没有名字的一律不匹配。"
            "接单时的确认语就写成{{AGENT_NAME}}按人设回的那一两句话；执行会话不再发消息，报告 dropped 结束。"
            "问它能不能去做某件事、需要它去查或去做的，不归这条，归「点名{{AGENT_NAME}}」。打招呼的回复里不答应以后去做什么事。"
            "不算：别人之间聊天顺带提到{{AGENT_NAME}}、转述它的话、讨论机器人本身、对别人说的话、单独的表情或「收到」「谢谢」。"
        ),
    },
    {
        "id": "peer-agent",
        "name": "同事 Agent 协作",
        "enabled": True,
        "instruction": (
            "机器人名单里的 AI 同事请{{AGENT_NAME}}回答一个属于{{AGENT_NAME}}职责的具体子问题：某份小样的质检结论、某个反例怎么复现、"
            "某个基准的质量规范。只做只读查询、分析和准备草稿，按 dsh-superagent-colleague-agents 技能回复。"
            "花钱、改机器或生产状态、对外承诺、发私人材料、题目内容和交付包，一律不做，回复需要哪位人类负责人确认。"
            "闲聊、致谢、转述、不属于{{AGENT_NAME}}职责的请求不接。"
            "例外：AI 同事按委托单转来的小样质检委托（写明了小样位置、给谁、对标什么）属于{{AGENT_NAME}}的主责，按 dsh-superagent-sample-review 正常接单；"
            "要开临时机超过额度、或改生产数据，仍按规矩找负责人。"
        ),
    },
    {
        # Jiaqi Chen 2026-11-28 在供应商小样群：「以后看到压缩包或者是什么链接，你判断一下是不是小样，是的话自动质检一下」
        "id": "auto-sample-qc",
        "name": "群里发的小样自动质检",
        "enabled": True,
        "instruction": (
            "只在这些群匹配（看消息所在话题的键 feishu:<群 ID>:… 里的群 ID）：{{AUTO_QC_CHAT_LIST}}。在这些群里，有人发了压缩包（zip、rar、7z、tar.gz 等）或链接"
            "（飞书文件、云盘、对象存储下载链接、网盘、GitHub 仓库），或者转发了带这类文件的消息，"
            "没有 @{{AGENT_NAME}}也要判断它是不是小样（给客户试看的样题、题包、任务包、数据样本）："
            "看文件名和链接路径（task、sample、小样、题、benchmark、数据、某个基准名，如 TB、ALE、OSWorld、CAD、CUA、programbench）、"
            "同一个人前后几条消息的说明、群里的上下文。是小样就接单，按 dsh-superagent-sample-review 质检，结果回到发文件那条消息的话题里。"
            "不匹配：论文、文章、会议或表单链接、图片、截图、需求文档单独一份、AI 同事机器人发的简报和台账、{{AGENT_NAME}}自己发的报告；"
            "群里明说「先别质检」「不用质检」「只是存档」的；看不出是不是小样的不接。"
            "同一个人连着发的几个文件（比如题目包和参考解、轨迹包分开发）算一份小样，后到的挂到同一张工单上，不另开；"
            "已经有工单在质检这份文件（同名文件，或发的人随后 @ 了{{AGENT_NAME}}交办）时，挂到那张工单上，不重复开。"
            "这条规则接的单可以在发文件那条消息的话题里直接问发的人："
            "判断不出对标哪个基准时问一句（带上你的猜测）；觉得多一份信息能判得更准（客户、验收要求、轨迹、上一版反馈）时也去要；"
            "问的同时先做不依赖答案的部分。花钱超出临时机额度、对外承诺、把题目内容发给别人，照样先问负责人。"
        ),
    },
    {
        # Jiaqi Chen 2026-12-10 在供应商小样群：「你能不能看到消息就开干，不要等别人 @ 你，无关消息不用回，但是和你任务有关的，你就自己开干」
        "id": "proactive",
        "name": "和{{AGENT_NAME}}的活有关、没 @ 也接",
        "enabled": True,
        "instruction": (
            "只在{{AGENT_NAME}}所在的群里匹配，不管有没有 @、发的人在不在名单上。消息没点名{{AGENT_NAME}}，但明显属于它的活，就接单直接开干，不等别人来 @："
            "一、小样质检的活：有人在群里要求、催问或讨论某份小样的质检、复检、对比、能不能发给客户（「这个谁来看下」「这包质检了吗」「这版改好了，再验一下」「这两份哪个好」），"
            "或者问{{AGENT_NAME}}之前出过的质检结论、报告、数字（「上次那份为什么退」「这包过了几道」）；"
            "二、点名之后的接续：同一个人刚 @ 过{{AGENT_NAME}}、或{{AGENT_NAME}}刚在这里回过话（30 分钟内），接着补充材料、更正要求、追问进度；"
            "三、它负责的事有人在等：别人（包括 AI 同事机器人）问「这个有人跟吗」「{{AGENT_NAME}}那边呢」、或者明显在等小样质检的结果。"
            "群里已经有工单在做这件事时，挂到那张工单上，不重复开单。"
            "不匹配：别人之间的闲聊和讨论、对别人说的话、点名了别的人或别的机器人去做的事、量产题包和返修（归白金之星、疯狂钻石、大肥鱼）、"
            "AI 同事机器人自己的进度和交付通报、已经有别人接手并在做的事、只发文件链接（归「群里发的小样自动质检」）、致谢和「收到」；"
            "看不出和{{AGENT_NAME}}的活有关的不接，接了也不另外说话。接了以后按 Ticket scope 办，需要拍板的照样先问。"
        ),
    },
]

RULE_CONF = {**CONF, "AUTO_QC_CHAT_LIST": "、".join(AUTO_QC_CHATS) or "（未配置，不匹配任何群）"}
RULES = [{**r, "name": agentconf.render(r["name"], RULE_CONF), "instruction": agentconf.render(r["instruction"], RULE_CONF)}
         for r in RULES_TEMPLATE if r["id"] != "auto-sample-qc" or AUTO_QC_CHATS]

POLICY_FEISHU = {
    # 能直接派活的人：HW + 研发组（新）群成员（启动时和点「立即同步」时从群里同步）；未配置研发组则同步主工作群。
    "allowed": [OWNER, *CO_OWNERS],
    "syncChat": (RND_CHAT if RND_CHAT["chatId"] else WORK_CHAT)["chatId"],   # 空字符串 = 不同步
    # 登记的 AI 同事机器人（应用 ID cli_xxx 或 open_id）：只有名单里的机器人发来的消息才会交给判断。
    # 来自 agent.conf 的 PEER_BOTS（「ID:名字」用分号隔开），面板里另加的也保留。
    "bots": [{"id": i.strip(), "name": n.strip()[:100]} for i, _, n in
             (x.partition(":") for x in CONF.get("PEER_BOTS", "").split(";") if x.strip())],
    # OPEN_CHATS、AUTO_QC_CHATS：谁发的、有没有 @ 都交给判断（推断候选），由规则决定接不接（Jiaqi 2026-12-10）。
    "admission": {c: {"listedUnaddressed": "inferred", "unlistedAddressed": "inferred", "unlistedUnaddressed": "inferred"}
                  for c in [*OPEN_CHATS, *AUTO_QC_CHATS]},
}

EVAL = {
    # auto：符合上面规则的推断候选（点名、同事 Agent）会被接单。想先只观察，改成 observe。
    "mode": "auto",
    "timeoutSeconds": 1200,
    # 主会话既判断要不要接单，也负责把结果写成发到群里的话，用强模型保证质量。
    "model": MODEL,
}


def bot_groups():
    """机器人当前所在的群；LISTEN_GROUPS=all（默认）时这些群都收全部消息。"""
    if CONF.get("LISTEN_GROUPS", "all") != "all":
        return []
    out, token = [], ""
    while True:
        params = {"page_size": 100, **({"page_token": token} if token else {})}
        p = subprocess.run([FEISHU["cli"], "api", "GET", "/open-apis/im/v1/chats", "--as", "bot", "--params", json.dumps(params),
                            "--format", "json"], capture_output=True, text=True, timeout=60)
        d = json.loads(p.stdout).get("data") or {}
        out += [{"chatId": c["chat_id"], "name": (c.get("name") or "")[:60], "listen": "all"} for c in d.get("items") or []]
        token = d.get("page_token") or ""
        if not d.get("has_more") or not token:
            return [c for c in out if c["chatId"] != WORK_CHAT["chatId"]]


def prepare_command(clone: Path) -> str:
    c = str(clone)
    return (
        f'git -C {c} fetch --no-tags "https://github.com/$DSH_SUPERAGENT_GITHUB_REPOSITORY.git" '
        f'"${{DSH_SUPERAGENT_GITHUB_PR_HEAD:-HEAD}}:refs/dsh-superagent/$DSH_SUPERAGENT_TICKET" &&\n'
        f'git -C {c} worktree add -b "agent/$DSH_SUPERAGENT_NAME" "$DSH_SUPERAGENT_DIR" '
        f'"refs/dsh-superagent/$DSH_SUPERAGENT_TICKET"'
    )


def call(method, path, body=None):
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode()
    req = urllib.request.Request(API + path, data=data, method=method,
                                 headers={"x-orchestrator-request": "1", "content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{method} {path} 被拒绝（{e.code}）：{e.read().decode()[:2000]}")


def wait_ready(after_restart=False):
    """重启后等管理接口重新可用。"""
    deadline = time.time() + 180
    if after_restart:
        time.sleep(3)
    while time.time() < deadline:
        try:
            return call("GET", "state")
        except (SystemExit, urllib.error.URLError, ConnectionError, OSError):
            time.sleep(2)
    raise SystemExit("等了 3 分钟，dsh-superagent 管理接口没有恢复；看 dsh-superagent/.artifacts 里最新的日志。")


def put(block, value, dry):
    settings = call("GET", "settings")
    if block.startswith("source:"):
        rev = next(s["revision"] for s in settings["sources"] if s["id"] == block[7:])
    else:
        rev = settings["blocks"][block]["revision"]
    if dry:
        print(f"[dry-run] PUT settings/{block}\n{json.dumps(value, ensure_ascii=False, indent=1)}")
        return
    r = call("PUT", f"settings/{block}", {"value": value, "revision": rev})
    print(f"已保存 {block}（版本 {r.get('revision')}）" + ("，服务重启中" if r.get("restarting") else ""))
    if r.get("restarting"):
        wait_ready(after_restart=True)


def prompt_config():
    r = lambda path: agentconf.render(path.read_text(encoding="utf8"), CONF).strip()
    communication = r(ROOT / "prompts/communication.md").replace("{persona}", r(ROOT / "prompts/persona.md"))
    skills = {p.stem: r(p) for p in sorted((ROOT / "skills").glob("*.md"))}
    left = [k for k, v in {"communication": communication, **skills}.items() if "{{" in v]
    if left:
        raise SystemExit(f"这些内容里还有没替换的占位符，检查 agent.conf：{', '.join(left)}")
    return {"communication": communication, "scope": r(ROOT / "prompts/scope.md"), "delivery": r(ROOT / "prompts/delivery.md"), "skills": skills}


def save_prompts(dry):
    current = call("GET", "prompts")["current"]
    config = prompt_config()
    # 保留团队对内置部分的覆盖（目前没有）。
    if current["config"].get("overrides"):
        config["overrides"] = current["config"]["overrides"]
    if dry:
        print(f"[dry-run] PUT prompts：三段共 {sum(len(config[k]) for k in ('communication', 'scope', 'delivery'))} 字，"
              f"技能 {', '.join(config['skills'])}")
        return
    r = call("PUT", "prompts", {"config": config, "baseRevision": current["revision"]})
    print(f"已保存提示词和技能（版本 {r.get('revision')}）：{', '.join(config['skills'])}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--github", default=os.environ.get("DAFEIYU_GITHUB_REPO", CONF.get("GITHUB_REPO", "")), help="工作仓库 owner/name")
    ap.add_argument("--github-cli", default=str(HOME / ".local/bin/gh-agent"))
    ap.add_argument("--clone", default=str(ROOT), help="工作仓库的本地克隆，工单从它建 worktree")
    ap.add_argument("--only", choices=["prompts", "settings", "policy"], default=None,
                    help="policy：只写飞书来源（收哪些群）和接单规则，不动评估、执行环境和 GitHub 设置（面板里改过的并发数、推理强度不会被覆盖）")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    wait_ready()
    if a.only != "prompts":
        listed = {c["chatId"] for c in FEISHU["chats"]}
        chats = [*FEISHU["chats"], *[g for g in bot_groups() if g["chatId"] not in listed]]
        put("source:feishu", {"enabled": True, "config": {**FEISHU, "chats": chats}}, a.dry_run)
        print("收全部消息的群：" + "、".join(c["name"] or c["chatId"] for c in chats))
        policy = call("GET", "settings")["blocks"]["policy"]["value"]
        live = policy.get("sources", {}).get("feishu", {}).get("bots") or []
        mine = {b["id"] for b in POLICY_FEISHU["bots"]}
        feishu = {**POLICY_FEISHU, "bots": POLICY_FEISHU["bots"] + [b for b in live if b["id"] not in mine]}
        # 已同步的成员和面板里加的机器人保留，不被覆盖。
        synced = policy.get("sources", {}).get("feishu", {}).get("allowed", [])
        feishu["allowed"] = synced if any(x["id"] == OWNER["id"] for x in synced) else [OWNER, *synced]
        put("policy", {**policy, "rules": RULES, "sources": {**policy.get("sources", {}), "feishu": feishu}}, a.dry_run)
    if a.only in (None, "settings"):
        put("eval", EVAL, a.dry_run)
        executor = call("GET", "settings")["blocks"]["executor"]["value"]
        executor = {**executor, "maxWorkers": int(CONF.get("MAX_WORKERS", 3)), "model": MODEL}
        if a.github:
            executor["prepare"] = prepare_command(Path(a.clone))
        put("executor", executor, a.dry_run)
        if a.github:
            put("source:github", {"enabled": True, "config": {"repository": a.github, "cli": a.github_cli}}, a.dry_run)
    if a.only in (None, "prompts"):
        save_prompts(a.dry_run)
    state = call("GET", "state")
    problem = state["setup"].get("problem")
    print("当前状态：" + ("正常" if not problem else f"等待设置：{problem['detail']}")
          + ("" if not state["setup"].get("feishuProblem") else f"；飞书：{state['setup']['feishuProblem']['detail']}"))


if __name__ == "__main__":
    sys.exit(main())
