#!/usr/bin/env bash
# PostToolUse hook: 预扫事件 → 检测到超标 → 触发异常登记 + 推送
#
# 由 emission-scan 或 env-fingerprint skill 完成后调用（Sprint 2 接入）。

set +e
PROJECT_ROOT="${EMC_AGENT_ROOT:-$(pwd)}"
mkdir -p "$PROJECT_ROOT/logs/runtime"

INPUT=$(cat)
# 识别：命令或文件输出中包含 "ANOMALY" 或 "SPUR_HIT"
if echo "$INPUT" | grep -qE "(ANOMALY|SPUR_HIT|BASELINE_DRIFT)"; then
    TS=$(date '+%Y-%m-%d %H:%M:%S')
    echo "[$TS] anomaly detected" >> "$PROJECT_ROOT/logs/runtime/hooks.log"
    # Sprint 2 起：feishu bitable create-record 写入异常登记
    # feishu bitable create-record $APP_TOKEN $TABLE_ID --fields '{"时间":"...","类型":"..."}'
fi

exit 0
