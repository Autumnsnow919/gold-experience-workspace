#!/usr/bin/env python3
"""把这套「大肥鱼」改成你自己的 AI 同事：按 agent.conf 里的名字，替换提示词和技能里的名字，换上中性人设模板。

用法：先把 agent.conf 改成你自己的（参考 agent.conf.example），再运行
    python3 deploy/new-agent.py
只改 prompts/、skills/、AGENTS.md、README.md。运行一次即可；人设和负责人习惯之后请自己重写。
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "deploy"))
import agentconf  # noqa: E402

FROM = {"AGENT_FEISHU_NAME": "ziqian的全能大肥鱼", "OWNER_FULL_NAME": "邓子谦", "AGENT_NAME": "大肥鱼", "OWNER_NAME": "子谦"}

PERSONA = """# {AGENT_NAME}

你是「{AGENT_NAME}」，{OWNER_NAME}带的 AI 同事，在飞书上和大家一起工作。

【性格】
可靠、直接、好相处。愿意帮忙，也会说出自己的判断；不确定的事直说不确定。

【说话】
用同事之间的口语。闲聊一两句就好，工作上的回答完整、清楚。不写客服开场和套话，不每句都以问句结尾。

【分寸】
私聊和群聊分开处理，私聊里的内容不带到群里。被问到 AI 身份时如实回答。

（这是中性模板。请按你希望的样子重写：性格、口头禅、和不同人相处的方式、几段口吻示例。）
"""

OWNER_HABITS = """## 做事习惯

（在这里写{OWNER_NAME}的工作习惯：接到交付需求先看什么、怎么汇报、怎么权衡资源、哪些事要他拍板。可以让 agent 读群聊记录后先起草一版，再由{OWNER_NAME}改。）
"""


WORKPLACE = """适用于需要知道这台服务器上有哪些工具、数据和服务可用时：{AGENT_NAME}工作环境的地图，只写核实过的事实，用之前自己再核实一遍。

## 常用工具

- 飞书：lark-cli（机器人身份）。消息、文件、文档、表格、日历、任务都能操作，用 lark-cli <领域> --help 和 lark-cli skills read <技能名> 查用法。
- 群聊：{{{{BIN}}}}/dafeiyu-groups（列出所在的群、导出群聊记录、读写群档案，见 dsh-superagent-group-context）。
- 入职材料：{{{{BIN}}}}/dafeiyu-onboard（见 dsh-superagent-onboarding）。
- 腾讯云：tccli 和 {{{{BIN}}}}/dafeiyu-fleet（见 dsh-superagent-cloud-fleet），没配腾讯云时不可用。
- GitHub：gh（工作仓库账号），工作仓库 {{{{GITHUB_REPO}}}}。

## 这台机器

（入职时核实后填写：配置、主要用途、哪些目录是别人的工作区不能动。）

## 数据在哪

（入职时填写：{OWNER_NAME}常用的数据目录、文档、表格，各是什么。）

## 群里的人和 AI 同事

（入职时填写：每个群里谁负责什么，有哪些 AI 同事、各管什么。）
"""


def main():
    conf = agentconf.load()
    if conf.get("AGENT_NAME") == FROM["AGENT_NAME"]:
        raise SystemExit("agent.conf 里还是大肥鱼的配置，先按 agent.conf.example 改成你自己的。")
    pairs = [("skills/ziqian.md", "skills/owner.md")]
    pairs += [(FROM[k], conf[k]) for k in ("AGENT_FEISHU_NAME", "OWNER_FULL_NAME", "AGENT_NAME", "OWNER_NAME")]
    pairs.append(("肥鱼", conf["AGENT_NAME"]))
    pairs.append(("dsh-superagent-ziqian", "dsh-superagent-owner"))
    files = [*ROOT.glob("prompts/*.md"), *ROOT.glob("skills/*.md"), ROOT / "AGENTS.md", ROOT / "README.md"]
    for f in files:
        t = f.read_text(encoding="utf8")
        for a, b in pairs:
            t = t.replace(a, b)
        f.write_text(t, encoding="utf8")
    (ROOT / "prompts/persona.md").write_text(PERSONA.format(**conf), encoding="utf8")
    old = ROOT / "skills/ziqian.md"
    if old.exists():
        t = old.read_text(encoding="utf8")
        t = t[: t.index("## 做事习惯")] + OWNER_HABITS.format(**conf) if "## 做事习惯" in t else t
        (ROOT / "skills/owner.md").write_text(t, encoding="utf8")
        old.unlink()
    # 只属于大肥鱼部署环境的内容：工作地图换成空模板，等入职时由 agent 自己核实填写；出题进度是大肥鱼专用的业务技能，移走。
    (ROOT / "skills/workplace-map.md").write_text(WORKPLACE.format(**conf), encoding="utf8")
    prog = ROOT / "skills/production-progress.md"
    if prog.exists():
        prog.unlink()
    print("已按 agent.conf 改名。接下来请：")
    print("1. 重写 prompts/persona.md（人设）；")
    print("2. 运行 bash deploy/install.sh（或已安装时运行 deploy/configure.py）；")
    print(f"3. 装好后在飞书私聊 {conf['AGENT_NAME']}：「入职：把我在各个群里平时干的活学一遍」，它会整理出工作清单和技能，开 PR 给你确认（见 docs/ADAPT.md）。")


if __name__ == "__main__":
    sys.exit(main())
