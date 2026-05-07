---
description: 查看问题单状态或创建新问题单。交给 issue-tracker agent 处理。
argument-hint: [问题单号 | new | list]
allowed-tools: Read, Bash
---

# /track — 问题单追踪

## 用法

```
/track                       # 列出本人负责的进行中问题单
/track EMC-2026-00123        # 查看指定问题单详情
/track new                   # 进入新问题单录入引导
/track list --overdue        # 列出超期问题
```

## 执行

委派给 `issue-tracker` agent；在 Sprint 0 返回"Sprint 1 起可用"。
