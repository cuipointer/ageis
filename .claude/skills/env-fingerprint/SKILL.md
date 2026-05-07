---
name: env-fingerprint
description: 暗室背景噪声指纹采集与比对。每 15 分钟或测试开始前触发一次，偏离基线超过阈值则告警。
---

# env-fingerprint · 环境基线指纹

## 何时使用

- `/loop 15m /env-fingerprint` 自动触发
- 测试开始前的基线采集
- 异常怀疑环境问题时手动触发

## 执行

1. 读取 `data/baselines/<chamber>/baseline.json`（基线指纹）
2. 当前扫频 → 按频段计算底噪差值
3. 差值 > 阈值（默认 1 dB）→ 写入异常登记 + 通知
4. 否则记录到 `data/baselines/<chamber>/history/`

## 阈值策略

- GPS 频段：0.5 dB（严格）
- LTE：1 dB
- WiFi：1.5 dB

## 当前状态

Sprint 0：stub。
Sprint 2：接入频谱仪后真实可用。
