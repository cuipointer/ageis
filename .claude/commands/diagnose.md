---
description: 启动 Desense 诊断流程（委派 Echo·Desense 的六步流程 + 本项目问题单联动）
argument-hint: <受扰体频段> <场景> [平台] [现象描述]
allowed-tools: Read, Write, Bash, Grep, Glob
---

# /diagnose — Desense 诊断

用户输入：`$ARGUMENTS`

## 执行流程

### 阶段 1 · 参数解析与问题单关联

1. 从 `$ARGUMENTS` 提取字段：
   - **受扰体频段**：W24 / W5 / LLB / LMB / LHB / GL1 / GL5
   - **场景**：normal / lcd / ddr / video / vib / fc / rc / charger / usb
   - **平台**（可选）：AS2 / O11 等
   - **现象描述**：自由文本（如 "4~7 dB 全频段"）
2. 如果输入含问题单号（`EMC-YYYY-NNNNN`）：
   - 调用 `python3 tools/issue_tracker.py get <id>` 读取详情
   - 把问题单中的 `测试条件` / `现象描述` / `超标幅度_dB` 合并入特征包
3. 参数缺失或歧义 → 用一次性问题向用户索取，不强行推断

### 阶段 2 · 委派 Echo 六步流程

读取并按 [vendor/echo/.claude/commands/diagnose.md](../../vendor/echo/.claude/commands/diagnose.md) 的六步流程执行。

**路径映射**（Echo 文档中的相对路径 → 本项目实际路径）：

| Echo 引用 | 实际路径 |
|-|-|
| `knowledge/decision-tree.md` | `vendor/echo/knowledge/decision-tree.md` |
| `knowledge/matrix/matrix-table.md` | `vendor/echo/knowledge/matrix/matrix-table.md` |
| `knowledge/matrix/matrix.yaml` | `vendor/echo/knowledge/matrix/matrix.yaml` |
| `knowledge/sops/...` | `vendor/echo/knowledge/sops/...` |
| `knowledge/methodology/...` | `vendor/echo/knowledge/methodology/...` |
| `knowledge/cases/` | `vendor/echo/knowledge/cases/` + 本项目 `knowledge/cases/` |

### 阶段 3 · 本项目扩展（Sprint 1 新增）

完成 Echo 六步流程后：

1. **案例匹配（前置）**：在 Echo Step 4 前，额外调用 `case-matcher` skill 对本项目 `knowledge/cases/` 做相似匹配
   - 高置信度命中（相似度 ≥ 0.85） → 走快速通道，输出"历史案例命中：CASE-YYYY-MM-NNN，建议直接参考方案 XXX"
   - 否则进入标准六步
2. **结论回写**：诊断完成后，如果起点是问题单号：
   - 调用 `python3 tools/issue_tracker.py update <id> --status 整改中 --diagnosis "<三要素结论>"`
3. **后续动作路由**（Step 6 扩展）：
   - 用户确认诊断 → 调 `rectify-advisor`（Sprint 3 起）
   - 整改完成 → 人工关单 → `case-keeper` 自动入库

## 典型调用

```
# 无问题单，直接诊断
/diagnose W24 rc AS2 4~7dB 全频段

# 关联问题单诊断
/diagnose EMC-2026-00001

# 不完整（会触发追问）
/diagnose W24
```

## 当前阶段

Sprint 1：Echo 委派链路就绪；阶段 3 扩展（问题单回写）可用。
Sprint 3+：自动联动 rectify-advisor，无需人工触发。
