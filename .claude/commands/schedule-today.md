---
description: 日度排程冲突检查。由 CronCreate "57 8 * * *" 自动触发，也可手动调用。
argument-hint: [--window N]
allowed-tools: Read, Bash
---

# /schedule-today — 日度排程检查

## 用法

```
/schedule-today              # 今日 + 未来 3 日
/schedule-today --window 7   # 今日 + 未来 7 日
```

## 执行

```bash
python3 tools/schedule_planner.py today --window 3
```

## 输出

- 本期所有计划清单（按开始时间排序）
- 冲突清单（资源类型、资源、重叠时段）
- 无冲突则静默退出（code 0）；有冲突退出码非 0 便于 cron 判断

## Sprint 状态

- Sprint 0-3：stub
- **Sprint 4（当前）**：✅ 真实可用（委派 schedule-planner agent / tools/schedule_planner.py）

## 依赖

- 飞书多维表"测试计划表"必须有数据才能工作
- 人员字段建议填写以启用"测试员冲突"检测
