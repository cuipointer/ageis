---
name: engineering-logger
description: 日度工程日志记录。当用户完成一项工作、调用诊断、或明确要求"记录日志"时触发。追加写入 logs/daily/YYYY-MM-DD.md。
---

# engineering-logger · 日志记录

## 何时使用

- 用户完成诊断、整改、案例入库后主动调用
- 用户请求"记录一下"、"加到日志里"
- /ingest-today 命令末尾自动追加

## 执行

1. 打开 `logs/daily/YYYY-MM-DD.md`（不存在则创建）
2. 追加一条记录：`- HH:MM [类别] 内容摘要 [关联问题单号 / 案例 ID]`
3. 可选：`git add logs/daily/<date>.md && git commit`（仅当用户明确要求）

## 日志条目 schema

```
- 14:32 [diagnose] 完成 EMC-2026-00123 诊断，三要素：OSC × W24 × 辐射
- 14:45 [rectify] 推荐软件展频措施，预估改善 4 dB
- 15:10 [ingest] 案例 CASE-2026-05-001 写入知识库
```

## 当前状态

Sprint 0 起可用（纯文件操作，无外部依赖）。
