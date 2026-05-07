---
name: harmonic-calc
description: 谐波命中计算工具。给定基频（如 OSC 19.2 MHz / DDR 时钟 / MIPI clock）、次数范围，快速验证是否命中目标受扰体频段。当用户询问"谐波命中"、"基频 × N 是否落在 xxx MHz"、或输入具体基频数值时触发。
---

# harmonic-calc · 谐波命中计算

## 何时使用

- 用户给出基频（如 `19.2 MHz`），询问是否在目标频段内有谐波
- `diagnose-desense` agent 诊断过程调用
- 设计审查阶段快速验证

## 用法

运行 `tools/harmonic_calc.py` 或直接调用 `vendor/echo/tools/harmonic_calc.py`：

```bash
python3 tools/harmonic_calc.py --base 19.2 --target-min 2400 --target-max 2500 --max-order 200
```

输出：
```
基频 19.2 MHz 命中 2400-2500 MHz 的谐波：
  N=125: 2400.0 MHz  ★
  N=126: 2419.2 MHz
  N=127: 2438.4 MHz
  N=128: 2457.6 MHz
  N=129: 2476.8 MHz
  N=130: 2496.0 MHz
```

## 当前状态

Sprint 0：调用 `vendor/echo/tools/harmonic_calc.py`（Echo 原生）。
Sprint 1：新增对 `tools/harmonic_calc.py` 本地壳的支持。
