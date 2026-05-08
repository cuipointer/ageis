# Loop 任务迁移：CronCreate → schedule routine

## 背景

Sprint 2 末注册的 3 个 MVP Loop 任务用的是 **Claude Code `CronCreate`**（会话内调度，最多 7 天）：

| Job ID | 频率 | 职责 |
|-|-|-|
| `5b865c03` | 每日 09:27 | 问题单超期催办 |
| `ad57e735` | 每日 18:03 | 日度闭环入库 + 索引重建 |
| `b78df893` | 周五 17:07 | 周度复盘 |

**问题**：CronCreate 存于内存，Claude 会话退出后任务消失。实际生产需要 **跨会话持久**。

## 目标

迁到 `schedule` skill 托管的 **远程 routine**（claude.ai 上执行），不依赖本地会话。

## 操作方式

在 Claude Code 会话中调用 `schedule` skill：

```
# 1. 问题单超期催办
schedule create \
  --name "EMC 问题单日度催办" \
  --cron "27 9 * * *" \
  --timezone "Asia/Shanghai" \
  --prompt "进入 /home/cuihan/workspace/workspace-ageis，运行 python3 tools/issue_tracker.py overdue-check，对超期问题调用 feishu bitable 在对应记录追加催办评论。无超期则静默返回。"

# 2. 日度闭环入库
schedule create \
  --name "EMC 日度闭环入库" \
  --cron "3 18 * * *" \
  --timezone "Asia/Shanghai" \
  --prompt "进入 /home/cuihan/workspace/workspace-ageis，执行：1) python3 tools/issue_tracker.py list --status 已关单 --include-closed 找今日关单；2) 对每条调 rectify_advisor.py backfill；3) python3 tools/case_vector_index.py build 重建索引；4) 追加到 logs/daily/YYYY-MM-DD.md。只在有新案例时发通知。"

# 3. 周五复盘
schedule create \
  --name "EMC 周五复盘" \
  --cron "7 17 * * 5" \
  --timezone "Asia/Shanghai" \
  --prompt "进入 /home/cuihan/workspace/workspace-ageis，运行 python3 tools/test_planner.py weekly。生成的 docs/reports/weekly-YYYY-WNN.md 做摘要推送给 Owner。"

# 4. 季度标准同步（Sprint 2 原计划）
schedule create \
  --name "EMC 季度标准差异同步" \
  --cron "0 9 1 */3 *" \
  --timezone "Asia/Shanghai" \
  --prompt "进入 /home/cuihan/workspace/workspace-ageis，运行 python3 tools/build_standards_index.py --live --diff。如有 added/removed/version_changed，写 docs/reports/standards-diff-YYYY-QN.md 并通知维护人员，不自动更新 index.yaml。"
```

## 迁移时机

建议在以下节点执行：

- ✅ Sprint 3 验收通过后（本方案）
- 首个真实项目周上线前
- 第一个工作日团队培训完成后

## 迁移清单

- [ ] 在 Claude Code 会话中逐条 `schedule create` 上述 4 个 routine
- [ ] `schedule list` 确认已生效
- [ ] 保留 CronCreate 24 小时并行观察，对比两边产出一致
- [ ] 确认 routine 工作正常后，`CronDelete` 清理 Session 内的
- [ ] 更新 `docs/reports/sprint*-gaps.md` 勾除 Loop 相关条目

## 停用清理

完成后停用本地 cron：

```
CronDelete id=5b865c03
CronDelete id=ad57e735
CronDelete id=b78df893
```

## 故障排查

如果 routine 失败：

1. `schedule list` 查看上次执行时间
2. 在 claude.ai 打开 routine 详情页查看执行记录
3. 本地复现：`cd /home/cuihan/workspace/workspace-ageis && claude -p "运行 python3 tools/test_planner.py weekly"`
