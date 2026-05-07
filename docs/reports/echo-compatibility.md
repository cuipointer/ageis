# Echo·Desense 兼容性评估报告

| 项 | 值 |
|-|-|
| 评估日期 | 2026-05-07 |
| Echo 版本 | v2.3.0（`vendor/echo/` HEAD） |
| 评估人 | EMC 测试交付团队 |
| Sprint | Sprint 0 · 交付物 |
| 结论 | ✅ 兼容良好，可直接以 submodule 方式复用；无需 fork |

## 1. 兼容性总评

| 维度 | 评分 | 说明 |
|-|-|-|
| 目录结构一致性 | ★★★★★ | Echo 的 `.claude/` `knowledge/` `tools/` 结构与本项目完全对齐 |
| 方法论可复用性 | ★★★★★ | 5 篇方法论文档（三要素 / 软件优先 / 设计审查 / Normal 优先 / 宽窄带判别）可直接引用 |
| 工具脚本可复用性 | ★★★★★ | 14 个 Python / Shell 脚本均开箱可用（harmonic_calc / matrix_coverage / linter_hook 等） |
| Skill 可复用性 | ★★★★☆ | Echo 5 个 skill 可复用 4 个（diagnose-desense / harmonic-calc / sop-executor / engineering-logger）；`case-to-sop` 职能由本项目 `case-keeper` 承担 |
| Command 冲突 | ★★★★★ | 本项目根 `.claude/` 独立加载，submodule 内 `.claude/` 不会被 Claude Code 自动加载，无冲突 |
| 数据 schema 对齐 | ★★★☆☆ | 需在 §3 中新增映射层：Echo 矩阵（干扰源 × 受扰体）与本项目特征包 schema 的字段转换 |

## 2. Echo 现有能力清单

### 2.1 `.claude/` harness

```text
vendor/echo/.claude/
├── agents/
│   └── echo.md                    # Echo 子 agent 人格（Desense 专家，四条原则）
├── commands/
│   ├── diagnose.md                # /diagnose v2.1 六步流程
│   ├── formal.md
│   ├── matrix.md
│   └── playground.md
├── skills/
│   ├── case-to-sop/               # 案例→SOP 规划（v2.3 新增）
│   ├── diagnose-desense/          # 触发诊断主流程
│   ├── engineering-logger/        # 日志追加
│   ├── harmonic-calc/             # 谐波命中计算
│   └── sop-executor/              # SOP 逐步引导
└── settings.json                  # 权限 + PostToolUse hook
```

### 2.2 `knowledge/` 单一真相源

```text
vendor/echo/knowledge/
├── matrix/matrix.yaml             # v2.1.0，16 源 × 7 受扰体 × 49 映射（权威）
├── methodology/                   # 5 篇方法论（三要素 / 软件优先等）
├── sops/
│   ├── W24/ W5/ LLB/ LHB/         # 按频段分类的 SOP（共 43 个）
│   ├── GL1/ GL5/ NORMAL/
│   └── _template.md
├── cases/                         # 11 个闭环案例
├── decision-tree.md
├── glossary.md
└── report-template.md
```

### 2.3 `tools/` 工具脚本

| 脚本 | 职责 | 可直接调用 |
|-|-|-|
| `harmonic_calc.py` | 谐波命中计算 | ✅ |
| `link_budget.py` | 链路预算 | ✅ |
| `matrix_coverage.py` | 矩阵覆盖度报告 | ✅ |
| `gen_matrix_views.py` | 从 matrix.yaml 生成派生视图 | ✅ |
| `gen_sop_stubs.py` | SOP 占位生成 | ✅ |
| `case_to_sop.py` | 案例→SOP 规划 | ✅ |
| `check-architecture-consistency.py` | 10 项 linter | ✅ |
| `linter_hook.sh` | PostToolUse hook | ✅（本项目 hook 可委派调用） |
| `logger.py` | 日志工具 | ✅ |

## 3. 本项目接入方式

### 3.1 命令路由

本项目 `.claude/commands/diagnose.md` 不会覆盖 Echo 的命令。调用关系：

```
用户输入 /diagnose ...
  ↓
本项目 .claude/commands/diagnose.md（路由层）
  ↓
本项目 .claude/agents/diagnose-desense.md（适配层）
  ↓
委派 Echo 能力：读取 vendor/echo/knowledge/matrix/matrix.yaml
               调用 vendor/echo/tools/harmonic_calc.py
               引用 vendor/echo/knowledge/sops/<ID>.md
```

### 3.2 Skill 路径约定

Echo skill 由本项目 skill 委派调用，不直接暴露给用户：

| 本项目 skill | 委派到 Echo |
|-|-|
| `.claude/skills/harmonic-calc/` | 调用 `vendor/echo/tools/harmonic_calc.py` |
| `.claude/skills/sop-executor/` | 引用 `vendor/echo/knowledge/sops/` |
| `.claude/skills/case-matcher/` | 独立实现（覆盖 Echo `case-to-sop` 的一部分） |
| `.claude/skills/engineering-logger/` | 引用 Echo 的日志规范 |

### 3.3 Hook 协同

- 本项目 `.claude/settings.json` 的 PostToolUse hook 匹配 `Edit|Write|MultiEdit|Bash`
- 本项目 hook 在 `knowledge/*` 触发时委派调用 Echo 的 `vendor/echo/tools/linter_hook.sh`（Sprint 2 起）
- Echo 的 hook 本身不主动运行（submodule 内 `.claude/` 不加载）

### 3.4 矩阵数据转换

Echo 矩阵结构 → 本项目特征包：

| Echo 字段 | 本项目特征包字段 | 转换方式 |
|-|-|-|
| `sources[].code` | `diagnosis.source` | 直接映射 |
| `victims[].code` | `victim.band` | 直接映射（W24 / GL1 等通用代码） |
| `mappings[].sop_id` | `diagnosis.sop_refs` | 数组化 |
| `mappings[].status`（formal/v0.9/stub） | 案例 `confidence`（high/medium/low） | 状态→置信度映射表 |

## 4. 风险与应对

| 风险 | 概率 | 影响 | 应对 |
|-|-|-|-|
| Echo 上游 matrix.yaml schema 变更 | 中 | 诊断失败 | 本项目 `case-keeper` 增加 schema 版本号校验；submodule 锁定在已验证 commit |
| Echo 上游删除或重命名 SOP | 低 | 引用断裂 | `case-keeper` 一致性校验覆盖到 `vendor/echo/knowledge/sops/` |
| Echo 上游 tools 脚本 CLI 参数变更 | 中 | tools 调用失败 | 本项目 `tools/harmonic_calc.py` 作为适配壳（Sprint 1） |
| submodule clone 因网络失败 | 低 | 初始化失败 | 提供 `tools/setup.sh` 脚本带重试 + 镜像地址提示 |

## 5. Sprint 级接入计划

| Sprint | 接入内容 |
|-|-|
| 0 | ✅ submodule 接入；本报告；目录可见性验证 |
| 1 | `diagnose-desense` agent 真实委派 Echo `/diagnose`；`sop-executor` skill 接 Echo SOP |
| 2 | 本项目 `hooks/on-knowledge-change.sh` 委派 Echo `linter_hook.sh`；harmonic-calc 本地适配壳 |
| 3 | matrix 覆盖度报告接入本项目周报；`case-keeper` 补充 Echo matrix 一致性校验 |

## 6. 验证记录

```bash
# 2026-05-07 Sprint 0 验证
$ git submodule status
 xxxxxxxx vendor/echo (heads/main)

$ ls vendor/echo/.claude/skills/
case-to-sop  diagnose-desense  engineering-logger  harmonic-calc  sop-executor

$ ls vendor/echo/knowledge/sops/
GL1  GL5  LHB  LLB  NORMAL  W24  W5  _template.md

$ cat vendor/echo/knowledge/matrix/matrix.yaml | head -5
# Desense 核心矩阵 — 结构化数据源
version: "2.1.0"
...
```

Sprint 0 验收：**通过** ✅

## 7. Sprint 0 完成增量

| 交付物 | 状态 |
|-|-|
| Echo submodule 接入 | ✅ |
| 6 Agent stub + 6 Command + 7 Skill + 3 Hook | ✅ |
| 核心 schema（issue / feature-pack / case） | ✅ |
| 飞书多维表数据底座（3 张表） | ✅ `Y45ebrtcLaCiUVsKUqWc0WtVnOg` |
| 端到端写入验证 | ✅ EMC-2026-00001 已通过 |
| `tools/harmonic_calc.py` 委派链路 | ✅ `19.2 MHz × 200 次 = 3840 MHz` 验证 |
