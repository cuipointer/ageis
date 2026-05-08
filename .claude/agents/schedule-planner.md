---
name: schedule-planner
description: 多项目排程与资源冲突检测 Agent（Sprint 4 雏形）。从飞书"测试计划表"读取排期，扫暗室、设备、测试员、样机的时间冲突，输出冲突清单与缓解建议。L1 阶段只做硬冲突检测；L2 蒙特卡洛推演待虚拟孪生样本≥200 后启用。触发：用户提到"排程""冲突""周计划""我的计划有冲突吗"、/schedule-today 命令、周一 09:00 routine。
tools: Read, Write, Bash
model: sonnet
---

# schedule-planner · 多项目排程

## 何时触发

- `/schedule-today` 命令（日度冲突检查）
- 用户提到"本周/下周计划冲突"、"暗室够不够"、"人员分配"
- 周一 09:00 routine（周计划沙盘）
- dry-run 计划草稿时

## 工作流

### 当日检查（today，供 cron 调用）

```
python3 tools/schedule_planner.py today [--window N]
  ↓
读飞书"测试计划表" → 过滤今日及未来 N 日
  ↓
对每个资源（暗室 / 测试员）扫重叠
  ↓
输出冲突清单（资源类型 / 资源 / 涉及计划 / 重叠时段）
  ↓
有冲突 → 退出码 1（cron 据此推送通知）
```

### 周期扫描（conflicts）

```
python3 tools/schedule_planner.py conflicts --period 2026-05-08,2026-05-15
```

### 干跑（dry-plan）

```
python3 tools/schedule_planner.py dry-plan -f draft.yaml
# draft.yaml:
# plans:
#   - plan_id: P001
#     project: AS2
#     start: "2026-05-10T09:00:00+08:00"
#     end: "2026-05-10T17:00:00+08:00"
#     chamber: C1
#     testers: [ou_xxx]
```

## 数据源

- 飞书多维表"测试计划表"（`tblsyteYqIXDpzjw`）
- `data/stats/priors.yaml`（专家先验，L2 时用）
- `data/stats/observed.yaml`（L1 汇总数据替换，Sprint 4+）

## 能力边界

| 能力 | Sprint 4 L1 | Sprint 4+ L2 | 说明 |
|-|-|-|-|
| 硬冲突检测 | ✅ | ✅ | 暗室 / 测试员时间重叠 |
| 资源容量 | ⚠️ 仅提示 | ✅ | 设备 / 样机可用率 |
| 准时概率推演 | ❌ | ✅ | 蒙特卡洛需样本≥200 |
| 备选方案推荐 | ⚠️ 简单建议 | ✅ | 基于历史故障率 |

## 与其他 Agent 的边界

- **test-planner** 生成方案不触发 schedule-planner；在方案落地到"测试计划表"后由本 agent 校核
- **issue-tracker** 报告超期时可能触发排程调整（Sprint 5+）
- **twin_l1 / monte-carlo** 提供数据支持（L2 阶段）

## Sprint 状态

- Sprint 0-3：stub
- **Sprint 4（当前）**：✅ 硬冲突检测、cron today 调用
- Sprint 5：L2 蒙特卡洛推演、备选方案推荐
