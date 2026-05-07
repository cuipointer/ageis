---
description: 问题单超期催办。由 CronCreate "27 9 * * *" 自动触发。
allowed-tools: Read, Bash
---

# /issue-followup — 问题单超期催办

## 超期阈值（工作日）

| 优先级 | 诊断中 | 整改中 | 待复测 |
|-|-|-|-|
| P0 | 1d | 2d | 1d |
| P1 | 3d | 5d | 3d |
| P2 | 7d | 10d | 5d |
| P3 | 15d | 20d | 10d |

## 执行

1. `feishu bitable search` 问题单表，过滤 `状态 != 已关单 且 当前状态停留天数 > 阈值`
2. 对每条超期问题：
   - 在问题单评论区追加催办
   - 通过飞书机器人 @责任人（Sprint 2+，当前仅记录到日志）
3. 汇总发给 Owner（`PushNotification`）

Sprint 1 起可用（基础版），Sprint 2 起接入机器人。
