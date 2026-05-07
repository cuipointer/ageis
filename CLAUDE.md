# EMC-Agent 项目行为规范

> 本文件是 Claude Code 进入本项目工作时的首要上下文，定义所有 Agent / 命令 / Skill 共享的行为约束。

## 一、项目定位

本项目是 **EMC 测试交付全流程 AI 赋能框架**。覆盖：测试排程、测试执行、问题诊断、整改验证、经验沉淀。

- 设计文档：飞书 V1.1（`docs/architecture/` 保存最近一次导出）
- 当前阶段：Sprint 0（预备）→ Sprint 1（诊断最小可用版）
- 诊断内核：复用开源 Echo·Desense（`vendor/echo/` submodule）

## 二、单一真相源

| 类别 | 真相源位置 | 不得在别处重复定义 |
|-|-|-|
| Agent / Command / Skill 清单 | `.claude/agents/` `.claude/commands/` `.claude/skills/` |
| 问题单 schema | `knowledge/schemas/issue.yaml` |
| 特征包 schema | `knowledge/schemas/feature-pack.yaml` |
| 案例库 | `knowledge/cases/*.yaml` |
| 专家先验分布 | `data/stats/priors.yaml` |
| 标准差异 | `knowledge/standards/*.md` |
| SOP 库 | `vendor/echo/knowledge/sops/` |
| 术语表 | `knowledge/glossary.md` |

修改以上文件必须走 Git PR。

## 三、核心工作原则

1. **先验证基线后诊断问题**：暗室基线未达标时，不进行场景诊断
2. **软件优先**：整改方案优先软件规避，其次硬件改动，最后设计级 review
3. **数据采集零摩擦**：能自动 100% 自动；必须手动 ≤ 30 秒完成
4. **置信度强制标注**：所有推演输出必须带置信区间（专家先验样本量 = 0 也要标注）
5. **人在回路**：问题定级、整改方案批准、计划发布三处必须人工确认

## 四、Agent 行为约束

- **禁止跨域直接调用**：测试域 Agent 不直接修改知识库文件；必须通过 `case-keeper` 入口
- **禁止在 Agent 内部实现推理核心**：Desense 诊断逻辑必须走 `vendor/echo/` 原生能力
- **Loop 任务轻逻辑**：L1（分钟级）任务只做"读取 + 阈值判断"，不调用 LLM 推理
- **异常可见**：任务失败必须通过 `PushNotification` 或异常告警入库，禁止静默失败
- **幂等性**：所有定时任务必须支持补跑漏单，不能因重启丢失状态

## 五、文件写入约束

- 写文件前先 Read（Claude Code 内建要求）
- 知识库 `knowledge/cases/*.yaml` 必须通过 `case-keeper` 或手工 PR 产生，不允许其他 Agent 直接写
- `data/stats/priors.yaml` 修改必须带来源标注（`source: expert_scoring` 等）
- 写入飞书多维表前先确认表 ID 与字段对应关系（见 `docs/guides/feishu-tables.md`）

## 六、命令路由

用户输入到 Claude Code 主会话后，按以下顺序路由：

1. **明确的 slash 命令**（如 `/diagnose`）→ 直接执行 `.claude/commands/` 对应文件
2. **问题描述（频段 + 场景 + 幅度）** → 触发 `diagnose-desense` skill
3. **问题单号引用**（如 `EMC-2026-00123`） → 触发 `issue-tracker` agent
4. **案例查询关键词** → 触发 `case-keeper` skill
5. **其他** → 主会话自主判断

## 七、提交规范

- 所有提交必须关联 Sprint 或问题单：`feat(sprint1): add issue-tracker agent` / `fix(case-keeper): correct schema validation`
- 禁止 `--no-verify` 跳过 hook
- 案例库 PR 必须通过 `case-keeper` 一致性校验（Sprint 1 实现）

## 八、当前阶段特殊说明

Sprint 0 期间多项能力处于 stub 状态，Agent / 命令 / Skill 文件存在但内容为占位。遇到 stub 请：

1. 返回 "Sprint X 起可用" 提示
2. 不要编造不存在的功能结果
3. 在 `docs/reports/sprint0-gaps.md` 追加未实现能力
