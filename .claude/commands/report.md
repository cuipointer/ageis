---
description: 生成测试报告初稿。交给 test-planner agent 处理。
argument-hint: <项目代号> [周期 YYYY-WW | 日期范围]
allowed-tools: Read, Write, Bash
---

# /report — 报告生成

## 用法

```
/report AS2                        # 生成 AS2 最近一周测试报告初稿
/report AS2 2026-W19               # 指定周
/report AS2 2026-05-01,2026-05-07  # 指定范围
```

## 执行

1. 读取飞书"EMC 问题单"对应项目、周期的数据
2. 合并频谱截图、整改记录
3. 按认证体系模板生成 Markdown 报告，落到 `docs/reports/`

Sprint 3 实现。
