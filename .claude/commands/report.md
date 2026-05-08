---
description: 生成 EMC 测试报告初稿或周报。委派给 test-planner agent + tools/test_planner.py。
argument-hint: [项目代号] [周期 | weekly]
allowed-tools: Read, Write, Bash
---

# /report — 报告生成

## 用法

```
/report                                  # 本周全项目周报
/report AS2                              # AS2 项目本周周报
/report AS2 2026-W19                     # 指定周（ISO 周数）
/report AS2 2026-05-04,2026-05-08        # 指定日期范围
/report --plan 手机 CE RE                 # 生成测试方案而非报告
```

## 执行

### 报告模式

```bash
python3 tools/test_planner.py weekly [--project AS2]
# or
python3 tools/test_planner.py report --project AS2 --period 2026-W19 -o docs/reports/foo.md
```

### 方案模式（--plan 前缀）

```bash
python3 tools/test_planner.py plan --product 手机 --cert CE --test RE -o docs/plans/plan-foo.md
```

## 输出位置

- 周报：`docs/reports/weekly-YYYY-WNN.md`
- 报告：`docs/reports/report-<project>-YYYY-WNN.md`（自定义 `-o` 可覆盖）
- 方案：`docs/plans/plan-<product>-<cert>-<test>.md`

## 数据源

- 飞书多维表 "EMC 问题单"
- `knowledge/cases/*.yaml`
- `knowledge/standards/*`（限值、用例、差异）

## Sprint 状态

- Sprint 0-2：stub
- **Sprint 3（当前）**：周报 + 方案 + 指定周期报告 全部可用
- Sprint 4：报告模板化（CE/FCC/CCC 各独立格式）+ Word/PDF 导出（外部工具依赖）
