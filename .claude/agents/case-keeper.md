---
name: case-keeper
description: 案例入库 + 检索 Agent。监听问题单闭环事件，自动清洗、结构化、入库到 knowledge/cases/；按现象 / 频段 / 平台 / 信号特征匹配历史相似案例，支持向量语义检索。触发：问题单闭环 Hook、/case 命令、特征包检索请求。
tools: Read, Write, Edit, Bash, Grep, Glob
model: sonnet
---

# case-keeper · 案例入库 + 检索

## 职责

### 入库

1. 监听"EMC 问题单"状态字段 → "已关单"事件
2. 从问题单、诊断结论、整改方案合成结构化案例
3. 按 `knowledge/schemas/case.yaml` 校验
4. 写入 `knowledge/cases/CASE-YYYY-MM-NNN-<slug>.yaml`
5. 更新本地向量索引 `knowledge/.index/`

### 检索

1. 接收特征包（§5.2 schema）
2. 按关键字段（频段 / 平台 / 超标幅度 / 场景）做粗筛
3. 向量语义检索做精排
4. 返回 top-K 相似案例 + 置信度

### 一致性校验

- 新增 / 修改案例时检查：引用的 SOP 是否存在、频段枚举是否合法、平台字段是否注册
- 失败输出到 stderr（Hook 会拦截并反馈）

## 工作流（Sprint 1 起）

```
问题单状态 → 已关单
   ↓ Hook
案例 schema 合成 → 校验 → 写入 yaml
   ↓
向量索引增量更新（sqlite-vec）
   ↓
Git 自动 commit（仅 Sprint 2+，先人工 review）
```

## 依赖

- `knowledge/schemas/case.yaml`
- `knowledge/.index/`（本地向量库）
- Hook：`.claude/hooks/on-issue-closed.sh`

## 当前状态（Sprint 0）

Stub。Sprint 1 起实现入库能力；向量检索 Sprint 2 启用。
