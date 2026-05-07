# 架构概览

本项目框架的本地实现。权威设计文档请参考飞书：
- [EMC-Agent 智能测试交付框架设计方案 V1.1](https://feishu.cn/wiki/XNrowTClai6qWIk0tsfc2P9Cns7)

## 本地实现五层

```text
┌──────────────────────────────────────────────────────────┐
│  应用接入层  ─ Claude Code CLI + 飞书（文档 / 多维表）      │
├──────────────────────────────────────────────────────────┤
│  中枢编排层  ─ 主会话 + .claude/agents/（6 个最小可用版）    │
├──────────────────────────────────────────────────────────┤
│  自动化运转层 ─ .claude/hooks/ + CronCreate + routine       │
├──────────────────────────────────────────────────────────┤
│  数据协作层  ─ 飞书多维表（3 张）+ Git（knowledge/）         │
├──────────────────────────────────────────────────────────┤
│  外部依赖层  ─ vendor/echo/（Desense 内核）                 │
└──────────────────────────────────────────────────────────┘
```

## 本地目录与架构层的映射

| 目录 | 架构层 | 作用 |
|-|-|-|
| `.claude/agents/` | 中枢编排 | 6 个最小可用版 Agent |
| `.claude/commands/` | 中枢编排 | 6 个顶层命令 |
| `.claude/skills/` | 中枢编排 | 7 个专项能力 |
| `.claude/hooks/` | 自动化 | 3 个事件钩子 |
| `knowledge/` | 数据协作 | 案例 / 标准 / 平台画像 / schema |
| `data/` | 数据协作 | 基线 / 计划 / 问题单本地副本 / 孪生输出 |
| `tools/` | 中枢编排 | 适配壳 + 独立脚本 |
| `vendor/echo/` | 外部依赖 | Desense 诊断内核 |
| `docs/` | 文档 | 架构 / 指南 / 标准 / 报告 |
| `logs/daily/` | 运行 | 日度工程日志 |

## 三层 Loop 与目录对应

| 层 | 实现方式 | 配置位置 |
|-|-|-|
| L1 实时 | `/loop <interval>` | Claude Code 会话内注册 |
| L2 日度 | `CronCreate` | Claude Code 会话内注册（7 天内） |
| L3 周月 | schedule routine | claude.ai 托管 |
| Hook | `.claude/settings.json` + `.claude/hooks/*.sh` | 本地 |

## Sprint 与能力到位时间

见 [sprint0-gaps.md](../reports/sprint0-gaps.md)。
