---
description: 启动 Desense 诊断流程。接收频段 + 场景 + 幅度 + 现象（自由文本），输出三要素结论与改善措施。
argument-hint: <受扰体频段> <场景> <平台> <现象描述>
allowed-tools: Read, Write, Bash, Grep, Glob
---

# /diagnose — Desense 诊断

把用户输入（$ARGUMENTS）解析为特征包，交给 `diagnose-desense` agent 处理。

## 典型调用

```
/diagnose W24 rc AS2 全频段 4~7dB
/diagnose GL1 vib O11U 前摄结构敏感 3dB
```

## 执行步骤

1. **解析参数**：受扰体频段 / 场景 / 平台 / 幅度 / 现象描述
2. **构造特征包**：按 `knowledge/schemas/feature-pack.yaml` schema
3. **委派给 diagnose-desense agent**：传入特征包
4. **输出**：三要素结论 + 改善措施 + 引用的 SOP 编号

## 当前阶段

Sprint 0：输出"Sprint 1 起可用，当前返回 stub 结果"

Sprint 1 起：真实接入 Echo `vendor/echo/.claude/commands/diagnose.md` 能力
