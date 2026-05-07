---
standard_id: CISPR 32(EN55032)
cert: CE
status: current
covers_tests: [RE, CE]
applies_to: [ITE_CE/RE, Common]
equivalence:
  eu_label: EN55032
  cn_modified_to: GB/T 9254.1
  deviation: 无重大修改
---

# CISPR 32 / EN 55032 — 多媒体设备电磁发射限值

## 范围

ITE（信息技术设备）和多媒体设备的 EMC 发射要求。手机/平板属于 **B 级设备**（主要在居住环境使用）。

## 限值（B 级）

### RE (30 MHz – 6 GHz)

详见 [../shared/test-limits.yaml](../shared/test-limits.yaml) `RE` 段。关键：

- 30-230 MHz: 30 dB(µV/m) @ 10m, QP
- 230-1000 MHz: 37 dB(µV/m) @ 10m, QP
- 1-3 GHz: PK 76 / AV 56 dB(µV/m) @ 3m
- 3-6 GHz: PK 80 / AV 60 dB(µV/m) @ 3m

### CE (150 kHz – 30 MHz)

详见 [../shared/test-limits.yaml](../shared/test-limits.yaml) `CE` 段。关键：

- 0.15-0.50 MHz: QP 66→56 / AV 56→46 dBµV
- 0.50-5 MHz: QP 56 / AV 46 dBµV
- 5-30 MHz: QP 60 / AV 50 dBµV

## 测试布置要求

见 [../shared/test-setup.yaml](../shared/test-setup.yaml) — 台式设备 + 非导电桌 + RGP 要求。

## 方法引用

- RE / CE 场地：CISPR 16-1-4
- RE 测量：CISPR 16-2-3
- CE 测量：CISPR 16-2-1

## 中国对应

**GB/T 9254.1**（修改自 CISPR 32:2015，无重大修改）。

## 引用来源

- docx §2.1 / §2.3
- sheet row 14
