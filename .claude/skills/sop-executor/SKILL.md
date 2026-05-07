---
name: sop-executor
description: 按 SOP 编号逐步引导执行测量。用户提供 SOP 编号（如 W24-01、GL1-05）或由诊断流程自动路由时触发。
---

# sop-executor · SOP 执行引导

## 何时使用

- 用户输入 SOP 编号（W24/W5/LLB/LHB/GL1/GL5/NORMAL 前缀）
- 诊断流程推导出特定 SOP
- 现场复测期间需要分步引导

## 用法

1. 读取 `vendor/echo/knowledge/sops/<category>/<sop-id>.md`
2. 按 8 章结构逐步引导（组合信息 → 理论预判 → 软件排查 → 硬件排查 → 结论模板 → 典型案例 → 检查表 → 附录）
3. 在 `data/sop-runs/` 记录每次执行

## 当前状态

Sprint 0：接入 Echo submodule 后可用。SOP 列表来自 `vendor/echo/knowledge/sops/`。
