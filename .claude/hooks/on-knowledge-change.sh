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

mkdir -p "$PROJECT_ROOT/logs/runtime"
echo "[$(date '+%Y-%m-%d %H:%M:%S')] knowledge change: $CHANGED_PATH" \
    >> "$PROJECT_ROOT/logs/runtime/hooks.log"

# Sprint 2: knowledge/cases/ 变更 → 重建向量索引（非阻塞）
if [[ "$CHANGED_PATH" == *"/knowledge/cases/"*".yaml" ]]; then
    if command -v python3 >/dev/null 2>&1 && [[ -f "$PROJECT_ROOT/tools/case_vector_index.py" ]]; then
        python3 "$PROJECT_ROOT/tools/case_vector_index.py" build \
            >> "$PROJECT_ROOT/logs/runtime/hooks.log" 2>&1 &
    fi
fi

# Sprint 4: knowledge/ 任意变更 → 跑 linter（全库校验）
if [[ -f "$PROJECT_ROOT/tools/linter.py" ]]; then
    python3 "$PROJECT_ROOT/tools/linter.py" 2>&1 \
        | tail -5 >&2
fi

# Sprint 2: knowledge/standards/*.yaml 变更 → 额外跑 standards audit
if [[ "$CHANGED_PATH" == *"/knowledge/standards/"*".yaml" ]]; then
    if [[ -f "$PROJECT_ROOT/tools/standards_tool.py" ]]; then
        python3 "$PROJECT_ROOT/tools/standards_tool.py" audit 2>&1 \
            | tail -3 >&2
    fi
fi

exit 0
