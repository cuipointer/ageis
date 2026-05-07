---
description: 日度排程冲突检查。由 CronCreate "57 8 * * *" 自动触发，也可手动调用。
allowed-tools: Read, Bash
---

# /schedule-today — 日度排程检查

## 执行

1. 读飞书"测试计划表"当日 + 未来 2 日记录
2. 按资源（暗室 / 设备 / 样机 / 人员）扫冲突
3. 冲突 → `PushNotification` 推送 + 在"异常事件登记"写入记录
4. 无冲突 → 静默（记 `logs/daily/YYYY-MM-DD.md`）

## 依赖

- 飞书多维表："测试计划表"
- Sprint 2 起：`schedule-planner` agent

Sprint 0：stub，打印"待 Sprint 2 实现"
