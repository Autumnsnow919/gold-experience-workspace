#!/usr/bin/env bash
# 打出可迁移的安装包：agent 本身（不含 .git 和运行数据）、带补丁历史的 dsh-superagent、安装说明。不含任何密钥。
# 用法：bash deploy/build-kit.sh [输出目录]
set -euo pipefail
ROOT="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
set -a; . "$ROOT/agent.conf"; set +a
SA="$DEPLOY_DIR/dsh-superagent"
STAMP=$(date +%Y%m%d)
NAME="$AGENT_ID-agent-kit-$STAMP"
OUTDIR="${1:-$DEPLOY_DIR/dist}"
WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
K="$WORK/$NAME"; mkdir -p "$K/agent" "$K/patches"
git -C "$ROOT" diff --quiet && git -C "$ROOT" diff --cached --quiet || { echo "agent 仓库有未提交的改动，先提交再打包"; exit 1; }
git -C "$ROOT" archive HEAD | tar -x -C "$K/agent"
git -C "$SA" bundle create "$K/dsh-superagent.bundle" main >/dev/null 2>&1
git -C "$SA" format-patch -q 8c32a9d..main -o "$K/patches"
cp "$ROOT/docs/INSTALL.md" "$K/README.md"; cp "$ROOT/docs/ADAPT.md" "$K/ADAPT.md"; cp "$ROOT/docs/PATCHES.md" "$K/PATCHES.md"
cp "$ROOT/docs/architecture.png" "$K/architecture.png"
(cd "$K" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
# 防漏：包里不能出现密钥的样子
PAT='sk-[A-Za-z0-9]{20,}|AKID[A-Za-z0-9]{20,}|gh[opsu]_[A-Za-z0-9]{20,}|BEGIN [A-Z ]*PRIVATE KEY|(appSecret|secretKey|secretId|app_secret)"?[:=] *"?[A-Za-z0-9]{16,}'
if grep -rIlE "$PAT" "$K" --exclude=*.bundle; then
  echo "上面这些文件里像是有密钥，停止打包"; exit 1
fi
mkdir -p "$OUTDIR"
tar -czf "$OUTDIR/$NAME.tar.gz" -C "$WORK" "$NAME"
echo "$OUTDIR/$NAME.tar.gz"
