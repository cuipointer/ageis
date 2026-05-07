# Sprint 1 端到端验收报告

| 项 | 值 |
|-|-|
| 报告日期 | 2026-05-07 |
| Sprint | Sprint 1 · 诊断最小可用版 |
| 结论 | ✅ 端到端验收通过 |

## 验收准则（引自 §8.2）

> 端到端跑通 1 个真实案例：问题录入 → 诊断 → 整改建议 → 结构化入库

## 验收步骤与结果

| 步骤 | 操作 | 后端命令 | 结果 |
|-|-|-|-|
| 1 | 创建问题单 | `issue_tracker.py create` | ✅ `EMC-2026-00001 (recviUVqDvgtfu)` |
| 2 | 更新为诊断中 + 写入诊断结论 | `issue_tracker.py update --status 诊断中 --diagnosis ...` | ✅ |
| 3 | 更新为整改中 + 写入整改措施 | `issue_tracker.py update --status 整改中 --rectification ...` | ✅ |
| 4 | 关单 | `issue_tracker.py close` | ✅ |
| 5 | 自动入库（关单问题单 → case.yaml） | `case_keeper.py ingest EMC-2026-00001` | ✅ |
| 6 | schema 校验 | `case_keeper.py validate` | ✅ |

## 能力可用性清单

### 已上线（Sprint 1 交付）

- ✅ `diagnose-desense` agent 委派 Echo `/diagnose` 六步流程
- ✅ `.claude/commands/diagnose.md` 路由并扩展问题单关联
- ✅ `tools/issue_tracker.py`：create / get / list / update / close / overdue-check
- ✅ `tools/case_keeper.py`：validate / ingest / search / list
- ✅ 案例库初始化（3 条历史案例移植自 Echo）
- ✅ 粗筛检索：`case_keeper search --band W24 --scenario rc` 命中 CASE-001 分数 7
- ✅ 端到端链路：飞书表 ↔ Python 工具 ↔ 本地案例库

### 待下 Sprint

- ⏳ L1/L2 loop 正式运行（命令已就绪，CronCreate / schedule routine 按需注册）
- ⏳ 向量检索（Sprint 2）
- ⏳ emission-analyzer 接入频谱仪（Sprint 2）
- ⏳ rectify-advisor 自动化（Sprint 3）

## 数据污染与清理

- **飞书表存在 10 条默认空行**（多维表创建时自动产生）。Sprint 0 未清理（安全拦截，需用户授权）。不影响功能，仅 list 显示干扰
- **EMC-2026-00001 端到端测试记录**：保留在飞书表（已关单状态），作为首个真实数据，后续 Sprint 2 可清理
- **CASE-2026-05-004 验收产物**：已本地清理，不提交到 knowledge/cases/

## 风险与观察

| 观察 | 影响 | 应对 |
|-|-|-|
| 飞书 datetime 字段必须传毫秒时间戳，非 ISO8601 | 初版 issue_tracker 首跑失败 | 已修复并记录经验 |
| case_keeper.ingest 启发式提取 band_code 覆盖有限（目前只处理 2400/5150/1561 带） | 部分非主流频段入库失败 | Sprint 2 改用 NLP 或强制问题单带 band 字段 |
| issue_tracker.list 展示空行（飞书默认行） | UI 感知 | 等 Sprint 2 用户授权后清理 |

## 附：验收交互记录（脱敏）

```
$ python3 tools/issue_tracker.py create --fields '{"产品形态":"手机",...,"超标幅度_dB":6.0,"优先级":"P1"}'
✅ 创建成功: EMC-2026-00001 (record_id=recviUVqDvgtfu)

$ python3 tools/issue_tracker.py update EMC-2026-00001 --status 诊断中 --diagnosis "三要素：..."
✅ 已更新 EMC-2026-00001: ['状态', '诊断结论']

$ python3 tools/issue_tracker.py update EMC-2026-00001 --status 整改中 --rectification "硬件整改：..."
✅ 已更新 EMC-2026-00001: ['状态', '整改措施']

$ python3 tools/issue_tracker.py close EMC-2026-00001
✅ 已更新 EMC-2026-00001: ['状态']

$ python3 tools/case_keeper.py ingest EMC-2026-00001 --platform AS2 --scenario rc \
    --source "后摄模组 OIS Driver IC" --coupling "辐射" --sop-refs "W24-02" --improvement-db 6
✅ 写入 knowledge/cases/CASE-2026-05-004-*.yaml

$ python3 tools/case_keeper.py validate knowledge/cases/CASE-2026-05-004-*.yaml
✅ 校验通过：1 个文件
```

**端到端耗时**：约 30 秒（不含思考 / 撰写诊断文本时间）
