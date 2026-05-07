#!/usr/bin/env bash
# PostToolUse hook: 监听 knowledge/ 目录变更，触发一致性校验（非阻塞）
#
# 输入（stdin）：Claude Code 事件 JSON
# 输出：stderr 上的警告；stdout 保持静默
#
# 退出码：
#   0 = 无问题或非本 hook 关注的文件（静默通过）
#   非 0 禁用 —— 本 hook 永远返回 0（非阻塞）

set +e  # 任何错误不影响 Claude 主流程

STAGE="${EMC_AGENT_STAGE:-sprint0}"
PROJECT_ROOT="${EMC_AGENT_ROOT:-$(pwd)}"

# 只处理 knowledge/ 下的文件变更
INPUT=$(cat)
CHANGED_PATH=$(echo "$INPUT" | python3 -c "
import json, sys
try:
    d = json.load(sys.stdin)
    print(d.get('tool_input', {}).get('file_path', ''))
except Exception:
    pass
" 2>/dev/null)

[[ -z "$CHANGED_PATH" ]] && exit 0
[[ "$CHANGED_PATH" != *"/knowledge/"* ]] && exit 0

# Sprint 0: linter 尚未实现，仅记录
mkdir -p "$PROJECT_ROOT/logs/runtime"
echo "[$(date '+%Y-%m-%d %H:%M:%S')] knowledge change: $CHANGED_PATH" \
    >> "$PROJECT_ROOT/logs/runtime/hooks.log"

# Sprint 2 起：调用 tools/linter.py 做 schema 校验 + 引用完整性
# if [[ -f "$PROJECT_ROOT/tools/linter.py" ]]; then
#     python3 "$PROJECT_ROOT/tools/linter.py" --path "$CHANGED_PATH" 2>&1 >&2
# fi

exit 0
