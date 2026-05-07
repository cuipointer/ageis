---
description: 日度闭环事件入库。由 CronCreate "3 18 * * *" 自动触发。
allowed-tools: Read, Write, Bash
---

# /ingest-today — 日度闭环事件入库

## 执行

1. `feishu bitable search` "EMC 问题单" 筛选当日状态变更为"已关单"的记录
2. 对每条：
   - 读取诊断结论、整改方案、前后对比
   - 构造 case.yaml（经 `case-keeper` agent）
   - 校验 schema → 写入 `knowledge/cases/`
   - 更新本地向量索引
3. 生成当日摘要写入 `logs/daily/YYYY-MM-DD.md`

## 依赖

- `case-keeper` agent
- `knowledge/schemas/case.yaml`

Sprint 1 起可用（不含向量索引），Sprint 2 起含向量索引。
