#!/usr/bin/env python3
"""自动查出 agent.conf 里的三个飞书 ID，省得手动去找：
  BOT_OPEN_ID    机器人自己的 open_id
  WORK_CHAT_ID   主工作群（机器人所在的群里选一个）和 WORK_CHAT_NAME
  OWNER_OPEN_ID  负责人的 open_id（在主工作群成员里按 OWNER_FULL_NAME / OWNER_NAME 找）

只填还没填的项（值为空或带「填」字）。--force 全部重新查，--dry-run 只打印不写。
前提：飞书应用已配好（lark-bot 能用），机器人已经被拉进主工作群，应用有「读取群信息」「读取群成员」权限。
用法：python3 deploy/feishu-ids.py [--force] [--dry-run]
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONF = ROOT / "agent.conf"
LARK = os.environ.get("AGENT_LARK") or str(Path.home() / ".local/bin/lark-bot")
sys.path.insert(0, str(ROOT / "deploy"))
import agentconf  # noqa: E402


def lark_get(path, params=None):
    cmd = [LARK, "api", "GET", path, "--as", "bot", "--format", "json"]
    if params:
        cmd += ["--params", json.dumps(params)]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    try:
        d = json.loads(p.stdout)
    except json.JSONDecodeError:
        raise SystemExit("飞书 CLI 没有返回结果，先确认 lark-bot 配好了：" + (p.stdout + p.stderr)[-300:])
    if d.get("ok") is False or d.get("code") not in (None, 0):
        raise SystemExit(f"飞书接口 {path} 报错（多半是应用缺权限）：" + json.dumps(d.get("error") or d.get("msg"), ensure_ascii=False)[:300])
    return d.get("data", d)


def paged(path, key="items", params=None):
    out, token = [], ""
    while True:
        q = {"page_size": 100, **(params or {}), **({"page_token": token} if token else {})}
        d = lark_get(path, q)
        out += d.get(key) or []
        token = d.get("page_token") or ""
        if not d.get("has_more") or not token:
            return out


def pick(title, options, label):
    """options: [(值, 说明)]。只有一个就直接用；多个时在终端里选。"""
    if len(options) == 1:
        return options[0]
    print(title)
    for i, (_, desc) in enumerate(options, 1):
        print(f"  {i}. {desc}")
    if not sys.stdin.isatty():
        raise SystemExit(f"有多个{label}可选，请在终端里运行本脚本手动选择，或直接在 agent.conf 里填写。")
    while True:
        s = input(f"选哪个{label}（输入序号）：").strip()
        if s.isdigit() and 1 <= int(s) <= len(options):
            return options[int(s) - 1]


def unset(v):
    return not v or "填" in v


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    conf = agentconf.load(CONF)
    new = {}

    if a.force or unset(conf.get("BOT_OPEN_ID")):
        d = lark_get("/open-apis/bot/v3/info")
        bot = d.get("bot") or d
        new["BOT_OPEN_ID"] = bot.get("open_id", "")
        print(f"机器人：{bot.get('app_name')}  open_id {new['BOT_OPEN_ID']}")

    chat = conf.get("WORK_CHAT_ID", "")
    if a.force or unset(chat):
        chats = paged("/open-apis/im/v1/chats")
        if not chats:
            raise SystemExit("机器人还不在任何群里：先把机器人拉进主工作群，再运行一次。")
        chat, name = pick("机器人在这些群里，选一个作为主工作群（这个群的所有消息它都会看，成员可以给它派活）：",
                          [(c["chat_id"], c.get("name") or c["chat_id"]) for c in chats], "群")
        new["WORK_CHAT_ID"], new["WORK_CHAT_NAME"] = chat, name
        print(f"主工作群：{name}  {chat}")

    if a.force or unset(conf.get("OWNER_OPEN_ID")):
        members = paged(f"/open-apis/im/v1/chats/{chat}/members", params={"member_id_type": "open_id"})
        names = {conf.get("OWNER_FULL_NAME"), conf.get("OWNER_NAME")} - {None, ""}
        hits = [m for m in members if m.get("name") in names]
        cand = hits or members
        if not cand:
            raise SystemExit("读不到群成员：确认应用有「读取群成员」权限。")
        if not hits:
            print(f"群成员里没有叫 {'/'.join(names)} 的人。")
        oid, desc = pick("这些人里谁是负责人：", [(m["member_id"], f"{m.get('name')}  {m['member_id']}") for m in cand], "人")
        new["OWNER_OPEN_ID"] = oid
        print(f"负责人：{desc}")

    if not new:
        print("agent.conf 里的飞书 ID 都已经填好了（要重新查加 --force）。")
        return
    changed = {k: v for k, v in new.items() if v and v != conf.get(k)}
    if not changed:
        print("查到的值和 agent.conf 里的一致，不用改。")
        return
    for k, v in changed.items():
        print(f"{'将' if a.dry_run else '已'}填入 {k}={v}（原来：{conf.get(k) or '空'}）")
    if a.dry_run:
        return
    text = CONF.read_text(encoding="utf8")
    for k, v in changed.items():
        if re.search(rf"^{k}=", text, flags=re.M):
            text = re.sub(rf"^{k}=.*$", f"{k}={v}", text, flags=re.M)
        else:
            text += f"\n{k}={v}\n"
    CONF.write_text(text, encoding="utf8")
    if (ROOT / ".git").exists():
        subprocess.run(["git", "-C", str(ROOT), "-c", f"user.name={conf.get('AGENT_NAME', 'agent')}", "-c", "user.email=noreply@localhost", "commit", "-q", "-m", "agent.conf：填入飞书 ID", "agent.conf"], check=False)


if __name__ == "__main__":
    sys.exit(main())
