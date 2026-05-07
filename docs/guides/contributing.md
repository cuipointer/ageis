# 贡献规范

## 分支策略

- `main`：可发布主干
- `sprintN/<feature>`：按 Sprint 命名，合入前必须过一致性校验
- `hotfix/<issue-id>`：紧急修复，关联问题单号

## 提交消息

```
<type>(<scope>): <summary>

[可选正文]
[可选关联问题单号 / 案例 ID]
```

- type: `feat` / `fix` / `refactor` / `docs` / `test` / `chore`
- scope: `sprint0` / `sprint1` / ... / `hooks` / `agents` / `case-keeper` 等
- 例：`feat(sprint1): case-keeper 支持 schema 校验`

## PR 要求

1. 必须通过 `.claude/hooks/on-knowledge-change.sh` 的一致性校验（未来版本）
2. 案例库修改必须标注来源问题单号
3. `CLAUDE.md` 或 `.claude/settings.json` 修改必须 ask 审核
4. 不使用 `--no-verify` 或 `--no-gpg-sign`

## 新增能力流程

### 新增 Agent

1. 在 `.claude/agents/<name>.md` 建文件，frontmatter 含 `name` `description` `tools` `model`
2. 在 `CLAUDE.md` §四 加行为约束（如需）
3. 在设计文档 §4.4 Agent 总览更新
4. 在 `docs/reports/sprint0-gaps.md` 勾除占位

### 新增 Skill

1. `.claude/skills/<name>/SKILL.md`
2. 触发条件必须明确（description 里写清"何时触发"）
3. 避免与既有 skill 触发条件重叠

### 新增 Hook

1. `.claude/hooks/<event>-<scope>.sh`，带执行位
2. 必须为非阻塞（失败不影响 Claude 主流程）
3. 写日志到 `logs/runtime/hooks.log`

## 代码规范

- Python 3.11+
- 统一使用 type hints
- 新增脚本必须带 `--help` 和模块文档字符串
- 禁止在脚本中硬编码飞书 token / 用户 id

## 案例库规范

- 文件名 `CASE-YYYY-MM-NNN-<slug>.yaml`
- schema 见 `knowledge/schemas/case.yaml`
- 必须关联原始问题单号
- `confidence` 字段：首次入库默认 `medium`，经 2 次以上验证升 `high`
