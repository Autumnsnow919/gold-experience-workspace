#!/usr/bin/env bash
# 安装或迁移一个基于 dsh-superagent + DSH TUI 的飞书 AI 同事（默认是「大肥鱼」）。
#
#   用法：在解压后的安装包目录里运行  bash agent/deploy/install.sh
#   先改好 agent/agent.conf（新 agent 先运行 python3 agent/deploy/new-agent.py，见 INSTALL.md）。
#
# 每一步先检查，已经做过的跳过，重复运行是安全的。需要 sudo（装到 /opt）。
# 过程中会在终端里问你三样密钥：DeepSeek API key、飞书应用密钥（App Secret）、GitHub 登录（浏览器验证码）。
# 密钥只写进本机各自的配置，不进安装包、不进 Git 仓库。
set -euo pipefail

KIT="$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)"     # 安装包根目录
SRC_AGENT="$KIT/agent"
[ -f "$SRC_AGENT/agent.conf" ] || { echo "找不到 $SRC_AGENT/agent.conf"; exit 1; }
set -a; . "$SRC_AGENT/agent.conf"; set +a
: "${AGENT_ID:?agent.conf 缺 AGENT_ID}" "${DEPLOY_DIR:?agent.conf 缺 DEPLOY_DIR}" "${FEISHU_APP_ID:?agent.conf 缺 FEISHU_APP_ID}"

NODE_VERSION=v24.22.3
DSH_VERSION=0.2.1-rc.5          # dsh-superagent 支持 0.2.1；0.2.2 改了子 agent 接口，不兼容
TUI_VERSION=0.20.1
LARK_VERSION=1.0.100
NODE_BIN=/opt/node24/bin
LOCAL_BIN="$HOME/.local/bin"
AGENT_DIR="$DEPLOY_DIR/$AGENT_ID"
SA_DIR="$DEPLOY_DIR/dsh-superagent"
DSH_HOME_DIR="$DEPLOY_DIR/dsh-home"
STATE="$DEPLOY_DIR/state"
LARK_DIR="$HOME/.lark-cli-$AGENT_ID-bot"
step() { printf '\n== %s\n' "$*"; }
have() { command -v "$1" >/dev/null 2>&1; }
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT

step "1/12 检查系统工具"
for c in curl tar xz git tmux python3 zstd sudo; do have "$c" || { echo "缺少 $c，请先安装（例如 sudo apt-get install -y $c）"; exit 1; }; done
mkdir -p "$LOCAL_BIN" "$DEPLOY_DIR" "$STATE"; chmod 700 "$STATE"
case ":$PATH:" in *":$LOCAL_BIN:"*) ;; *) echo "提示：把 $LOCAL_BIN 加到 PATH（新开终端通常自动生效）"; export PATH="$LOCAL_BIN:$PATH";; esac

step "2/12 Node.js 24（装到 /opt/node24，不动系统自带的 Node）"
if [ "$("$NODE_BIN/node" -v 2>/dev/null || true)" != "$NODE_VERSION" ]; then
  f="node-$NODE_VERSION-linux-x64.tar.xz"
  curl -fsSL -o "$TMP/$f" "https://nodejs.org/dist/$NODE_VERSION/$f"
  (cd "$TMP" && curl -fsSL "https://nodejs.org/dist/$NODE_VERSION/SHASUMS256.txt" | grep " $f\$" | sha256sum -c -)
  sudo mkdir -p /opt/node24 && sudo tar -xJf "$TMP/$f" -C /opt/node24 --strip-components=1
fi
"$NODE_BIN/node" -v

step "3/12 DSH $DSH_VERSION、dsh-tui $TUI_VERSION、pnpm、飞书 CLI $LARK_VERSION"
npm_g() { sudo env PATH="$NODE_BIN:$PATH" "$NODE_BIN/npm" install -g --prefix /opt/node24 \
  --allow-scripts=@deepseek-ai/dsh-subprocess-local,koffi,node-pty,@google/genai,protobufjs,@larksuite/cli "$@" >/dev/null; }
[ "$(PATH="$NODE_BIN:$PATH" "$NODE_BIN/dsh" --version 2>/dev/null || true)" = "$DSH_VERSION" ] || npm_g "@deepseek-ai/dsh@$DSH_VERSION"
[ -x "$NODE_BIN/dsh-tui" ] || npm_g "@deepseek-harness-tui/dsh-tui@$TUI_VERSION"
[ -x "$NODE_BIN/pnpm" ] || npm_g pnpm@10
[ -x "$NODE_BIN/lark-cli" ] || have lark-cli || npm_g "@larksuite/cli@$LARK_VERSION"
for n in dsh dsh-tui dst pnpm; do
  cat > "$LOCAL_BIN/$n" <<EOF
#!/bin/sh
# 用 /opt/node24 的 Node 24 运行 $n；没设 DEEPSEEK_API_KEY 时从部署目录的 secrets.env 读。
PATH="$NODE_BIN:\$PATH"; export PATH
if [ -z "\$DEEPSEEK_API_KEY" ] && [ -r "$DEPLOY_DIR/secrets.env" ]; then set -a; . "$DEPLOY_DIR/secrets.env"; set +a; fi
exec "$NODE_BIN/$n" "\$@"
EOF
  chmod +x "$LOCAL_BIN/$n"
done
LARK_REAL="$(PATH="$NODE_BIN:$PATH" command -v lark-cli)"

step "4/12 GitHub CLI（装到 /opt/gh，只给 agent 账号用）"
if ! /opt/gh/bin/gh --version >/dev/null 2>&1; then
  v=$(curl -fsSL https://api.github.com/repos/cli/cli/releases/latest | python3 -c "import json,sys;print(json.load(sys.stdin)['tag_name'].lstrip('v'))")
  f="gh_${v}_linux_amd64.tar.gz"
  curl -fsSL -o "$TMP/$f" "https://github.com/cli/cli/releases/download/v$v/$f"
  (cd "$TMP" && curl -fsSL "https://github.com/cli/cli/releases/download/v$v/gh_${v}_checksums.txt" | grep " $f\$" | sha256sum -c -)
  sudo mkdir -p /opt/gh && sudo tar -xzf "$TMP/$f" -C /opt/gh --strip-components=1
fi
cat > "$LOCAL_BIN/gh-agent" <<EOF
#!/bin/sh
# $AGENT_NAME 专用 GitHub CLI：只用 agent 账号自己的登录，和你本人的 gh 分开。
GH_CONFIG_DIR="\$HOME/.config/gh-agent" exec /opt/gh/bin/gh "\$@"
EOF
chmod +x "$LOCAL_BIN/gh-agent"

step "5/12 腾讯云 CLI（可选：查机器、进机器看）"
if ! have tccli; then
  have uv || curl -LsSf https://astral.sh/uv/install.sh | sh
  "$HOME/.local/bin/uv" tool install tccli >/dev/null || echo "tccli 没装上，腾讯云相关功能先不可用"
fi

step "6/12 部署 agent 仓库到 $AGENT_DIR"
if [ ! -d "$AGENT_DIR/.git" ]; then
  mkdir -p "$AGENT_DIR" && cp -a "$SRC_AGENT/." "$AGENT_DIR/"
  (cd "$AGENT_DIR" && { [ -d .git ] || git init -q -b main; } && git add -A && git -c user.name="$AGENT_NAME" -c user.email=noreply@localhost commit -qm "安装 $AGENT_NAME" || true)
else
  echo "已存在，保留现有仓库（要更新就用 git 拉取）"
fi
for f in "$AGENT_DIR"/bin/*; do ln -sf "$f" "$LOCAL_BIN/$(basename "$f")"; done
ln -sf "$AGENT_DIR/bin/dafeiyu" "$LOCAL_BIN/$AGENT_ID"

step "7/12 构建 dsh-superagent（上游 8c32a9d + 本地补丁，见 PATCHES.md）"
if [ ! -d "$SA_DIR/.git" ]; then git clone -q "$KIT/dsh-superagent.bundle" "$SA_DIR" -b main; fi
(cd "$SA_DIR" && PATH="$NODE_BIN:$PATH" "$NODE_BIN/pnpm" install --frozen-lockfile >/dev/null 2>&1 || PATH="$NODE_BIN:$PATH" "$NODE_BIN/pnpm" install >/dev/null)
(cd "$SA_DIR" && PATH="$NODE_BIN:$PATH" "$NODE_BIN/pnpm" build >/dev/null)

step "8/12 DeepSeek API key"
if [ ! -s "$DEPLOY_DIR/secrets.env" ]; then
  read -r -s -p "输入 DeepSeek API key（不回显）：" KEY; echo
  umask 077; printf 'DEEPSEEK_API_KEY=%s\n' "$KEY" > "$DEPLOY_DIR/secrets.env"; unset KEY
fi
chmod 600 "$DEPLOY_DIR/secrets.env"

step "9/12 DSH 配置档 dsh-tui（TUI + Web 面板 + superagent，一个进程）"
P="$DSH_HOME_DIR/profiles/dsh-tui"; mkdir -p "$P"
export DSH_HOME="$DSH_HOME_DIR"
if [ ! -d "$P/node_modules/dsh-superagent" ]; then
  printf '{"name":"dsh-profile-dsh-tui","private":true,"dependencies":{},"dsh":{"profile":{"bundles":["@deepseek-ai/dsh-base"]}}}\n' > "$P/package.json"
  printf 'packages:\n  - .\n\nnodeLinker: hoisted\nautoInstallPeers: false\n' > "$P/pnpm-workspace.yaml"
  printf '# dsh profile root. Edit cordis.patch.yml, not this file.\n[]\n' > "$P/cordis.yml"
  "$LOCAL_BIN/dsh" plugin --profile dsh-tui add "@deepseek-harness-tui/dsh-tui@$TUI_VERSION" >/dev/null
  "$LOCAL_BIN/dsh" plugin --profile dsh-tui add "link:$SA_DIR" >/dev/null
fi
python3 - "$P/package.json" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p))
d["dsh"]["profile"]["bundles"] = ["@deepseek-ai/dsh-base", "@deepseek-ai/dsh-web-app", "@deepseek-harness-tui/dsh-tui", "dsh-superagent"]
json.dump(d, open(p, "w"), indent=2)
PY
cat > "$P/cordis.patch.yml" <<EOF
# $AGENT_NAME：dsh-tui（操作台）+ Web 面板 + dsh-superagent 跑在同一个 DSH 进程里。由 install.sh 生成。
- id: webserver
  config:
    host: 127.0.0.1
    port: $PANEL_PORT
- id: dsh-superagent
  config:
    stateDir: $STATE
- id: dsh-superagent-feishu
  disabled: false
- id: agent-default-model
  config:
    provider: deepseek-official
    model: $MODEL
    reasoningEffort: high
EOF

step "10/12 飞书机器人（只能以机器人身份操作的独立配置）"
cat > "$LOCAL_BIN/lark-bot" <<EOF
#!/bin/sh
# $AGENT_NAME 的飞书机器人 CLI：独立配置目录，严格限定机器人身份。
export LARKSUITE_CLI_CONFIG_DIR="$LARK_DIR"
exec "$LARK_REAL" "\$@"
EOF
chmod +x "$LOCAL_BIN/lark-bot"
if [ ! -s "$LARK_DIR/config.json" ]; then
  mkdir -p "$LARK_DIR" && chmod 700 "$LARK_DIR"
  read -r -s -p "输入飞书应用 $FEISHU_APP_ID 的 App Secret（不回显）：" SECRET; echo
  printf '%s' "$SECRET" | "$LOCAL_BIN/lark-bot" config init --app-id "$FEISHU_APP_ID" --app-secret-stdin >/dev/null; unset SECRET
fi
"$LOCAL_BIN/lark-bot" config strict-mode bot --global >/dev/null
"$LOCAL_BIN/lark-bot" api GET /open-apis/bot/v3/info --as bot --format ndjson | head -c 300; echo
# agent.conf 里还空着的飞书 ID（机器人、主工作群、负责人）自动查出来填上。
python3 "$AGENT_DIR/deploy/feishu-ids.py" || { echo "飞书 ID 没查全：按上面的提示处理（通常是机器人还没进群或缺权限），再重新运行本脚本"; exit 1; }
set -a; . "$AGENT_DIR/agent.conf"; set +a

step "11/12 GitHub 工作仓库 $GITHUB_REPO"
if ! "$LOCAL_BIN/gh-agent" auth status >/dev/null 2>&1; then
  if [ -t 0 ]; then "$LOCAL_BIN/gh-agent" auth login --hostname github.com --git-protocol https --web
  else echo "需要登录 agent 的 GitHub 账号：gh-agent auth login"; fi
fi
if "$LOCAL_BIN/gh-agent" auth status >/dev/null 2>&1; then
  "$LOCAL_BIN/gh-agent" repo view "$GITHUB_REPO" >/dev/null 2>&1 || "$LOCAL_BIN/gh-agent" repo create "$GITHUB_REPO" --private >/dev/null
  cd "$AGENT_DIR"
  git remote get-url origin >/dev/null 2>&1 || git remote add origin "https://github.com/$GITHUB_REPO.git"
  git -c credential.helper= -c "credential.https://github.com.helper=!GH_CONFIG_DIR=$HOME/.config/gh-agent /opt/gh/bin/gh auth git-credential" \
    push -q -u origin main 2>/dev/null || echo "推送没成功（远端可能已有内容），稍后手动处理"
fi

step "12/12 启动并写入配置"
"$LOCAL_BIN/$AGENT_ID" start || true
"$LOCAL_BIN/$AGENT_ID" configure || true
"$LOCAL_BIN/$AGENT_ID" status || true
cat <<EOF

安装完成。接下来：
- 进操作台：$AGENT_ID console（离开按 Ctrl-b 再按 d）。第一次进去会看到 TUI 的引导，按提示选中文即可。
- 状态文档：几分钟后 $AGENT_ID doc 会给出链接（需要飞书应用已开通建文档权限，见 INSTALL.md）。
- 腾讯云：没有凭据时运行 tccli configure 配一个子账号密钥。
- 定时自检（建议）：crontab -e 加两行
    @reboot sleep 60 && $LOCAL_BIN/$AGENT_ID check
    */10 * * * * $LOCAL_BIN/$AGENT_ID check
EOF
