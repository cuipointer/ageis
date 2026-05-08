# Sprint 0 遗留与未实现能力清单

> 本文件记录 Sprint 0 初始化时产生的 stub / 未实现能力。Sprint 1 开始每完成一项在此勾除。

## Stub 清单

### Agent（按 Sprint 落地进度）

- [x] `issue-tracker`：问题单 CRUD（Sprint 1 完成）
- [x] `test-planner`：方案 + 报告（Sprint 3 完成）
- [ ] `emission-analyzer`：频谱 + 基线，外部依赖设备 API
- [x] `diagnose-desense`：委派 Echo（Sprint 1 完成）
- [x] `rectify-advisor`：整改 + 验证（Sprint 3 完成）
- [x] `case-keeper`：入库 + 粗筛（Sprint 1）+ 向量检索（Sprint 2）

### Skill

- [ ] `emission-scan`：Sprint 2 接入真机
- [ ] `env-fingerprint`：Sprint 2 接入真机
- [x] `harmonic-calc`：委派 Echo（`tools/harmonic_calc.py` 适配壳）
- [x] `sop-executor`：委派 Echo（路径映射已就绪）
- [x] `case-matcher`：Sprint 1 粗筛可用（`tools/case_keeper.py search`）
- [ ] `monte-carlo`：Sprint 4
- [x] `engineering-logger`：Sprint 0 可用（纯文件操作）

### Hook

- [x] `on-knowledge-change.sh`：Sprint 0 stub，仅记日志
- [x] `on-issue-closed.sh`：Sprint 0 检测事件仅打印
- [x] `on-anomaly.sh`：Sprint 0 stub
- [ ] Sprint 2 起接入 `tools/linter.py` 做 schema 校验

### Command

- [x] `/diagnose`：Sprint 1 完成
- [x] `/track`：Sprint 1 完成
- [x] `/report`：Sprint 3 完成（底层 `tools/test_planner.py`）
- [x] `/schedule-today`：Sprint 4 完成（底层 `tools/schedule_planner.py`）
- [x] `/issue-followup`：Sprint 1 完成
- [x] `/ingest-today`：Sprint 1 完成

### 数据底座

- [x] 飞书多维表 "EMC 问题单"：`tblqwYmRIMx1XuOX`（2026-05-07）
- [x] 飞书多维表 "异常事件登记"：`tbl35xBQ0TXJBdUa`
- [x] 飞书多维表 "测试计划表"：`tblsyteYqIXDpzjw`
- [x] `data/feishu-tables.yaml` 中 APP_TOKEN / TABLE_ID / field_ids 已回填
- [x] 端到端写入验证：EMC-2026-00001 通过
- [ ] 飞书表权限分享给团队（审核通过后按成员列表补充 `feishu perm add`）
- [ ] 异常登记与计划表的 schema 反推（`knowledge/schemas/anomaly.yaml` / `plan.yaml`，Sprint 1）

### 工具脚本

- [x] `tools/harmonic_calc.py`：Sprint 0（委派 Echo）
- [x] `tools/issue_tracker.py`：Sprint 1
- [x] `tools/case_keeper.py`：Sprint 1
- [x] `tools/case_vector_index.py`：Sprint 2（向量检索）
- [x] `tools/build_standards_index.py`：Sprint 2
- [x] `tools/standards_tool.py`：Sprint 2
- [x] `tools/rectify_advisor.py`：Sprint 3 ✅
- [x] `tools/test_planner.py`：Sprint 3 ✅
- [x] `tools/schedule_planner.py`：Sprint 4 ✅
- [x] `tools/twin_l1.py`：Sprint 4 ✅（L1 数据孪生）
- [x] `tools/linter.py`：Sprint 4 ✅（7 类检查）
- [ ] `tools/monte_carlo_engine.py`：Sprint 5+（L2 需 ≥200 样本）
- [ ] `tools/device_adapter/spectrum_analyzer.py`：外部依赖设备 API

### Loop 注册（需审核通过后执行）

- [ ] CronCreate 每日 08:57 `/schedule-today`（Sprint 2 起）
- [ ] CronCreate 每日 09:27 `/issue-followup`（Sprint 1 起）
- [ ] CronCreate 每日 18:03 `/ingest-today`（Sprint 1 起）
- [ ] schedule routine 周五 17:00 周度复盘（Sprint 1 末）
- [ ] schedule routine 周一 09:00 周计划沙盘（Sprint 4）
- [ ] schedule routine 月初 09:00 设备校准预警（Sprint 2）
- [ ] schedule routine 季度初 09:00 标准差异同步（Sprint 3）

## 需决策的条目

1. **飞书多维表的创建位置**：个人知识库还是团队空间？审核通过后确认
2. **向量索引选型**：sqlite-vec vs chroma（Sprint 2 决策）
3. **专家先验分布打分**：谁来打？打几分？Sprint 1 末专题会议确定
4. **认证报告模板**：CE / FCC 各自模板源头？是否有现成 docx？Sprint 3 前确定
5. **设备 API 对接接口**：频谱仪品牌 / 型号 / SDK 语言？Sprint 2 前确定
