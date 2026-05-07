---
name: case-matcher
description: 基于特征包在案例库中做相似案例匹配。当用户描述现象（频段 + 场景 + 平台 + 幅度）且诊断流程尚未完成时触发，用于快速通道。
---

# case-matcher · 案例匹配

## 何时使用

- `diagnose-desense` 工作流阶段二（模式匹配）
- 用户主动检索历史案例
- 整改方案设计阶段寻找同类案例参考

## 用法

```python
# 伪代码
from tools.case_matcher import search
hits = search(feature_pack, top_k=5)
for h in hits:
    print(h.case_id, h.similarity, h.summary)
```

## 匹配逻辑

1. 关键字段粗筛：频段、平台系列、场景、超标量 ±3 dB 窗
2. 向量语义精排：对"现象描述"字段做 embedding + cosine 相似度
3. 返回 top-K + 置信度

## 当前状态

Sprint 0：stub（案例库为空）
Sprint 1：粗筛可用（3 个回填案例）
Sprint 2：向量检索可用（sqlite-vec）
