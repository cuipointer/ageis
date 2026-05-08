# Sprint 3 · 端到端验收报告

| 项 | 值 |
|-|-|
| 日期 | 2026-05-08 |
| Sprint | Sprint 3 · 管理层能力上线 |
| 结论 | ✅ 6 步完整链路通过，E2E 耗时约 45 秒 |

## 验收准则（引自 §8.2）

> 端到端跑通 1 个真实案例：问题录入 → **整改推荐** → **效果验证** → 结构化入库 → **周报生成**

Sprint 3 的增量验收点为 **整改推荐**、**效果验证**、**周报生成**（相对 Sprint 1）。

## 验收步骤与结果

| # | 操作 | 命令 | 结果 |
|-|-|-|-|
| 1 | 录入问题单 | `issue_tracker.py create` | ✅ `EMC-2026-00002` (GPS L1 DDR 3dB, P0) |
| 2 | 整改推荐 | `rectify_advisor.py recommend EMC-2026-00002` | ✅ 命中 CASE-003，设计级 3 dB 改善预估 |
| 3 | 效果验证 + 回写 | `rectify_advisor.py verify ... --before 3.0 --after 0.5 --write-back` | ✅ 改善 2.5 dB ≥ 阈值 → 自动关单 |
| 4 | 案例入库 | `rectify_advisor.py backfill EMC-2026-00002 ...` | ✅ `CASE-2026-05-004` 写入 + 索引重建 |
| 5 | 周报生成 | `test_planner.py weekly` | ✅ `docs/reports/weekly-2026-W19.md` |
| 6 | 向量检索复查 | `case_vector_index.py search "GPS 屏蔽"` | ✅ 新案例检索得到 [0.219] |

## 能力可用性清单

### Sprint 3 交付（已上线）

- ✅ `rectify-advisor` Agent 真实版：recommend / verify / backfill
- ✅ `tools/rectify_advisor.py`：3 子命令 + 自动回写 + 链接入库
- ✅ `test-planner` Agent 真实版：plan / report / weekly
- ✅ `tools/test_planner.py`：方案生成 + 报告生成 + 周报自动
- ✅ `/report` 命令真实化（路由到 test_planner）

### 端到端链路打通

```
issue_tracker.create
  ↓
diagnose-desense (委派 Echo /diagnose)
  ↓
rectify-advisor.recommend  ← 新
  ↓
rectify-advisor.verify     ← 新（自动关单）
  ↓
rectify-advisor.backfill → case-keeper.ingest
  ↓
case_vector_index.build    ← Hook 自动
  ↓
test-planner.weekly        ← 新
```

## 已知限制（Sprint 4 处理）

- `weekly` 报告"本期变更总数"过滤逻辑需优化（EMC-2026-00002 的修改没被计入，原因是过滤条件对 `last_modified_time` 解析不够鲁棒）
- 标准引用命中率字段占位，未实装
- Word/PDF 导出未支持（需外部模板引擎）
- Cron 在会话内 7 天有效，Sprint 4 迁到 schedule routine

## 引用测试数据（已清理）

- 问题单 EMC-2026-00002 保留在飞书（已关单状态）
- 测试案例 CASE-2026-05-004 本地已清理
- 向量索引回落到 3 条案例
