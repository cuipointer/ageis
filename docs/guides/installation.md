# 安装 / 初始化指南

## 依赖

- Git 2.30+
- Python 3.11+
- Node.js 18+
- Claude Code CLI（已安装）
- 飞书 CLI：`npm install -g @mi/feishu@latest --registry https://pkgs.d.xiaomi.net/artifactory/api/npm/mi-npm/`

## 克隆与初始化

```bash
git clone <本仓库 URL> emc-agent
cd emc-agent

# 拉取 Echo·Desense submodule
git submodule update --init --recursive

# 安装 Python 依赖（Sprint 2 起）
# pip install -r requirements.txt
```

## 验证安装

```bash
# 1. 检查 Claude Code 能读到配置
claude --help

# 2. 检查 Echo submodule
ls vendor/echo/knowledge/matrix/matrix.yaml    # 应存在

# 3. 检查飞书 CLI（用户需先登录）
feishu --version
feishu auth login     # 首次使用

# 4. 检查谐波计算（借道 Echo）
python3 tools/harmonic_calc.py --base 19.2 --target-min 2400 --target-max 2500
```

## 首次运行 Claude Code

```bash
cd /path/to/emc-agent
claude                 # 进入会话
```

Claude 会自动加载：
- 项目根 `CLAUDE.md`（行为规范）
- `.claude/settings.json`（权限 + hooks）
- `.claude/agents/`（6 个最小可用版 Agent）
- `.claude/commands/`（顶层命令）
- `.claude/skills/`（专项能力）

## 首次会话验证

```
> /diagnose W24 rc AS2 全频段 4~7dB
```

Sprint 0 期间返回 "Sprint 1 起可用"；Sprint 1 起返回真实诊断结果。

## 常见问题

**Q: submodule clone 失败？**

检查网络可访问 github.com；也可换用 mirror：
```bash
git config submodule.vendor/echo.url <mirror URL>
git submodule sync
git submodule update --init
```

**Q: feishu CLI 报未登录？**

```bash
feishu auth login
# 浏览器自动打开 OAuth 授权页
```

**Q: Agent 不自动触发？**

- 检查 `.claude/agents/<name>.md` frontmatter 的 `description` 字段（用于自动路由）
- 检查 `CLAUDE.md` §六"命令路由"章节的规则
