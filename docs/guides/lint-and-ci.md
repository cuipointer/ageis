# Lint 与 CI/CD 指南

> 本项目是**文本为主**的工程（YAML 案例、Markdown 标准、docs），Python 工具链是支撑角色。
> Lint 体系围绕"保护单一真相源"设计（对应 [CLAUDE.md](../../CLAUDE.md) §二）。

## 一、体系总览

| 层 | 工具 | 覆盖对象 | 触发时机 |
|-|-|-|-|
| P0 文本 | `yamllint` / `check-yaml` | 所有 `*.yaml` | pre-commit |
| P0 知识库 | `tools/linter.py` | `knowledge/**` + `data/stats/priors.yaml` | pre-commit |
| P0 Markdown | `markdownlint-cli2`（CI 阶段启用） | 所有 `*.md`（排除 vendor/logs/data） | CI |
| P1 Python | `ruff` + `ruff format` | `tools/**`、根目录 `*.py` | pre-commit |
| P2 流程 | `tools/check_commit_msg.py` | commit message 首行 | commit-msg hook |

## 二、阶段 A — 本地 pre-commit（当前已启用）

### 开发环境准备

```bash
# 1. 建项目 venv（PEP 668 限制，系统 pip 不能直装）
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements-dev.txt

# 2. 安装 git hook
.venv/bin/pre-commit install                        # pre-commit 阶段
.venv/bin/pre-commit install --hook-type commit-msg # commit-msg 阶段

# 3. 首次全量跑（可选，CI 未启用时建议每周跑一次）
.venv/bin/pre-commit run --all-files
```

### 常用命令

```bash
# 手动跑某个 hook
.venv/bin/pre-commit run ruff --all-files
.venv/bin/pre-commit run knowledge-linter --all-files

# 升级 hook 版本
.venv/bin/pre-commit autoupdate

# 临时跳过单个 hook（必须在下次提交补齐）
SKIP=ruff git commit -m "..."
```

### 失败豁免规则

- 禁止 `git commit --no-verify` 整体跳过（CLAUDE.md §七）
- 紧急情况允许 `SKIP=<hook-id>`，但**必须在下次提交前补齐**
- `knowledge-linter` / `commit-msg-prefix` **不得跳过**（真相源保护）

### 常见错误

| 错误 | 含义 | 处理 |
|-|-|-|
| `E701` | 单行 if: | `ruff format` 自动拆行 |
| `F841` | 未用变量 | 删除，或改为 `_` |
| `UP038` | isinstance tuple | 已在 `pyproject.toml` 忽略 |
| `yamllint: line too long` | YAML 行超 200 | 拆多行字符串（YAML 的 block scalar，`&#124;` 或 `>`）|
| `knowledge-linter: sop_refs not found` | 案例引用的 SOP 不存在 | 检查 `vendor/echo/knowledge/sops/` 或本项目 `knowledge/sops/` |

## 三、阶段 B — 远端 + CI（预置未激活）

### 升级触发条件

任一满足即走 B：
- 引入第二位 committer
- Sprint 2 启动
- 需对外展示交付物

### 升级步骤

1. **建远端仓库**
   - 私有仓优先（含飞书 secret / 产品型号）
   - 建议顺序：GitHub 私有 > Gitee 私有 > 自建 Gitea

2. **push 现有代码**
   ```bash
   git remote add origin <url>
   git push -u origin main
   ```

3. **激活 CI**
   编辑 [.github/workflows/ci.yml](../../.github/workflows/ci.yml)：
   ```yaml
   on:
     workflow_dispatch:    # 保留手动
     pull_request:
       branches: [main]
     push:
       branches: [main]
   ```

4. **配置 secrets**
   仓库 Settings → Secrets → Actions：
   - `FEISHU_APP_ID`
   - `FEISHU_APP_SECRET`
   - 其他按需

5. **Branch protection**
   把 `text-lint` / `schema-check` / `standards-idx` / `python-lint` 全设为必过
   强制 PR 评审（单人项目可关）

### CI job 分工

| job | 目标 | 耗时预估 |
|-|-|-|
| `text-lint` | yamllint + markdownlint | <30s |
| `schema-check` | tools/linter.py --strict | <10s |
| `standards-idx` | 重建 index 并 diff（零差异才过）| <15s |
| `python-lint` | ruff check + format --check | <20s |

### 未来增强（B2 之后）

- **Markdown 链接腐烂检测**：`lycheeverse/lychee-action`
- **术语一致性**：基于 `knowledge/glossary.md` 自写脚本
- **测试覆盖率**：引入 pytest（需先补测试，Sprint 5 议题）
- **部署/发布**：Sprint 6 起考虑文档自动发布到飞书知识库
