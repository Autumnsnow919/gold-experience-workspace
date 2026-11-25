"""读取实例配置 agent.conf（KEY=VALUE，# 后为注释），供部署脚本和工具共用。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(path=None):
    conf = {}
    p = Path(path) if path else ROOT / "agent.conf"
    for line in p.read_text(encoding="utf8").splitlines():
        line = line.split("#", 1)[0].strip()
        if "=" in line:
            k, v = line.split("=", 1)
            v = v.strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":   # 带空格的值要加引号，bash 也会读这个文件
                v = v[1:-1]
            conf[k.strip()] = v
    conf.setdefault("BIN", str(ROOT / "bin"))
    conf.setdefault("REPO_DIR", str(ROOT))
    return conf


def render(text, conf):
    """把 {{KEY}} 换成配置里的值；技能和提示词里的机器相关内容都用这种占位符。"""
    for k, v in conf.items():
        text = text.replace("{{" + k + "}}", v)
    return text
