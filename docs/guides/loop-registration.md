# Loop 注册指南

> Claude Code 的定时任务有三种机制，各有不同持久性。按用途选择。

## 三种调度机制对比

| 机制 | 持久性 | 粒度 | 适用 |
|-|-|-|-|
| `/loop <interval> <cmd>` | 会话内 | 分钟 | L1 实时守护（本会话工作期间） |
| `CronCreate` | 会话内最多 7 天 | 标准 cron | L2 日度任务（演示 / 开发期） |
| `schedule` routine | **跨会话持久**（claude.ai 托管） | 标准 cron | L3 周月任务 / 正式生产 |

**核心约束**：Claude Code 本地会话非持久。CronCreate 在会话结束后失效。正式长期运行任务必须用 schedule routine（远程托管）。

## MVP 阶段注册清单

### 会话内短期（CronCreate 演示用）

```
在 Claude Code 主会话内直接调用 CronCreate 工具：

CronCreate cron="27 9 * * *"  prompt="运行 /issue-followup 并汇报超期问题"
CronCreate cron="3 18 * * *"  prompt="运行 /ingest-today 并汇报今日闭环的案例数量"
CronCreate cron="57 8 * * *"  prompt="运行 /schedule-today 并汇报排程冲突（Sprint 2 起真实可用）"
```

### 跨会话长期（schedule routine）

```
schedule skill 创建远程 routine：

schedule create \
  --name "EMC 问题单日度催办" \
  --cron "27 9 * * *" \
  --prompt "运行 python3 tools/issue_tracker.py overdue-check，对发现的每条超期问题执行 feishu 评论催办"

schedule create \
  --name "EMC 日度闭环入库" \
  --cron "3 18 * * *" \
  --prompt "运行 /ingest-today"

schedule create \
  --name "EMC 周五复盘" \
  --cron "0 17 * * 5" \
  --prompt "扫本周所有新关单案例，生成 docs/reports/weekly-YYYY-WW.md 并附案例摘要"
```

### Hook（事件触发，本地 .claude/settings.json 内）

已配置：

| Matcher | 触发 Hook |
|-|-|
| `Edit\|Write\|MultiEdit` + 路径含 `knowledge/` | `on-knowledge-change.sh`（一致性校验） |
| `Bash` + 命令含 `update-record` + `已关单` | `on-issue-closed.sh`（闭环入库） |
| Bash 输出含 `ANOMALY` / `SPUR_HIT` / `BASELINE_DRIFT` | `on-anomaly.sh`（异常告警） |

## 操作规范

### 命名

| 类型 | 命名模板 |
|-|-|
| CronCreate | 不需要命名（按 cron 识别） |
| schedule routine | `EMC <场景> <频率>`，如 `EMC 问题单日度催办` |

### cron 分钟错峰

**禁止使用分钟 00 或 30**（全球用户集中在这两个时刻，API 会限流）：

| 时间点 | 推荐分钟 |
|-|-|
| 约 09:00 | `57 8` 或 `3 9` |
| 约 18:00 | `3 18` 或 `57 17` |
| 约 17:00 | `3 17` |

### 日志与告警

- 所有 Loop 任务必须有结果落地（表 / 文件 / 日志）
- 异常必须通过 `PushNotification` 推送，禁止静默失败
- 聚合类通知（非紧急）每日 18:00 批量发一次

## Sprint 1 的 Loop 任务

Sprint 1 仅启用以下 3 个关键 Loop：

| Cron | 功能 | 后端命令 |
|-|-|-|
| `27 9 * * *` | 问题单超期催办 | `python3 tools/issue_tracker.py overdue-check` |
| `3 18 * * *` | 日度闭环扫描 | `/ingest-today`（Sprint 1 简化为扫描关单问题单） |
| `0 17 * * 5` | 周五复盘 | 汇总本周关单案例 + 生成周报 |

**建议**：前两个用 CronCreate 在开发阶段验证（本会话内），验证稳定后迁移到 schedule routine。第三个直接用 routine。

## 取消与排查

```bash
# 查看 CronCreate 当前会话的任务
CronList

# 删除某个任务
CronDelete id=<ID>

# 查看 hook 执行日志
tail -f logs/runtime/hooks.log
```
