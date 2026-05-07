#!/usr/bin/env bash
# PostToolUse hook: 监听 Bash 工具执行，若识别到问题单关单动作则触发 case-keeper 自动入库
#
# 仅当 tool_input.command 包含特定关键词时触发：
#   - feishu bitable update-record ... 状态=已关单
# 其他情况静默通过。

set +e
STAGE="${EMC_AGENT_STAGE:-sprint0}"
PROJECT_ROOT="${EMC_AGENT_ROOT:-$(pwd)}"

INPUT=$(cat)
CMD=$(echo "$INPUT" | python3 -c "
import json, sys
try:
    d = json.load(sys.stdin)
    print(d.get('tool_input', {}).get('command', ''))
except Exception:
    pass
" 2>/dev/null)

# 关键词匹配（两类）：
#  1. feishu bitable update-record ... 已关单
#  2. 手动关单（case-keeper 入库脚本显式调用）
if echo "$CMD" | grep -qE "(update-record.*已关单|update-record.*关单)" 2>/dev/null; then
    mkdir -p "$PROJECT_ROOT/logs/runtime"
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] issue-closed event detected: $CMD" \
        >> "$PROJECT_ROOT/logs/runtime/hooks.log"

    # Sprint 1 起：异步触发入库脚本（不阻塞 Claude）
    # nohup python3 "$PROJECT_ROOT/tools/case_ingest.py" --trigger hook >/dev/null 2>&1 &

    # Sprint 0：仅提示
    echo "[hook] issue closed detected — ingest planned for Sprint 1" >&2
fi

exit 0
