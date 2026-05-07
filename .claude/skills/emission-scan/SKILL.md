---
name: emission-scan
description: 频谱预扫数据采集。当测试执行期间 /loop 5m 触发，或用户请求一次性预扫时启用。依赖频谱仪 SCPI 适配器。
---

# emission-scan · 频谱预扫

## 何时使用

- `/loop 5m /emission-scan` 自动触发
- 用户手动请求预扫并分析

## 执行

1. 调用 `tools/device_adapter/spectrum_analyzer.py` 读一次扫频
2. 按测试项标准（RE 等）比对限值
3. 超标 → 写入"异常事件登记"表并触发 Hook
4. 正常 → 静默

## 依赖

- 频谱仪 SCPI 适配器（Sprint 2 开发）

## 当前状态

Sprint 0：stub（无设备接入），返回模拟数据便于下游测试。
Sprint 2：接入真机。
