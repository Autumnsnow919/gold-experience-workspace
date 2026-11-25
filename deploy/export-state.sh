#!/usr/bin/env bash
# 导出这个 agent 的运行数据，用于整机迁移：工单记录、群档案、状态文档记录、DSH 会话历史。
# 注意：里面有群聊和私聊内容，只交给要接手这个 agent 的人，不要随安装包外发。不含任何密钥。
# 用法：bash deploy/export-state.sh [输出文件]；导出前会先停服务，导完再启动。
set -euo pipefail
ROOT="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
set -a; . "$ROOT/agent.conf"; set +a
OUT="${1:-$PWD/${AGENT_ID}-state-$(date +%Y%m%d-%H%M).tgz}"
CTL="$ROOT/bin/dafeiyu"
running=1; "$CTL" status >/dev/null 2>&1 || { [ $? -eq 1 ] && running=0; }   # 退出码 1 = 没在运行
[ "$running" = 1 ] && "$CTL" stop
cd "$DEPLOY_DIR"
tar -czf "$OUT" --exclude='state/work' --exclude='state/rehearsals' --exclude='state/panel-url' \
  state dsh-home/sessions dsh-home/storages 2>/dev/null
chmod 600 "$OUT"
[ "$running" = 1 ] && "$CTL" start >/dev/null
echo "已导出到 $OUT（含聊天内容，仅限接手的人）。新机器上：先解压到同一个 DEPLOY_DIR，再运行 install.sh。"
