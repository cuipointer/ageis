# 手机 CE 认证 · RE 测试方案

**生成**：`tools/test_planner.py plan --product 手机 --cert CE --test RE`  
**日期**：2026-05-08  
**状态**：初稿，待评审

---

## 一、测试概要

- 测试项：**RE** — 辐射发射（Radiated Emission）
- 频段：[30, 6000] MHz
- 单位：dB(µV/m)
- 检波：['QP', 'PK', 'AV']
- 环境：['SAC', 'FAR', 'FSOATS']
- 测量距离：[3, 10] m

## 二、适用标准

### limit

- `EN301489-1`
- `CISPR 32(EN55032)`

### method

- `CISPR 16-2-3`
- `CISPR 16-1-4`

## 三、限值要点

```yaml
class: B
source: GB/T 9254.1 / CISPR 32(EN55032)
limits:
- freq_range_mhz:
  - 30
  - 230
  limit: 30 dB(µV/m) @ 10m（折算 3m 约 40.45 dB(µV/m)）
  detection: QP
- freq_range_mhz:
  - 230
  - 1000
  limit: 37 dB(µV/m) @ 10m
  detection: QP
- freq_range_mhz:
  - 1000
  - 3000
  limit: peak 76 dB(µV/m) @ 3m; avg 56 dB(µV/m) @ 3m
  detection:
  - PK
  - AV
- freq_range_mhz:
  - 3000
  - 6000
  limit: peak 80 dB(µV/m) @ 3m; avg 60 dB(µV/m) @ 3m
  detection:
  - PK
  - AV
distance_correction_formula: L2 = L1 + 20*log(d1/d2)
note: 3m 法限值比 10m 法高 10.45 dB

```

## 四、测试用例

| 用例编号 | 制式 | 场景 | 天线 |
|-|-|-|-|
| `EMC_RE_GSM900_001` | GSM900 | Idle + Charging + Rear camera + WiFi/BT/NFC/GPS on + SIM1 | MAIN |
| `EMC_RE_LTE_B41_002` | LTE B41 | Link + 3.5 Earphone + Charging/TypeC Earphone + Front camera | MAIN |
| `EMC_RE_WCDMA_B1_003` | WCDMA B1 | Link + Charging + MoviePlay (Max volume) + WiFi/BT/GPS/NFC o | MAIN |
| `EMC_RE_USB_data_007` | USB | USB data from notebook to phone (USB 2.0 / USB 3.0) | MAIN |
| `EMC_RE_Reverse_charging_009` | 反向充电 | Reverse charging phone to phone |  |
| `EMC_RE_Wireless_charging_010` | GSM900 | Idle + Wireless charging + WiFi/BT/GPS/NFC on + SIM1 |  |
| `EMC_RE_USB30_DP_012` |  | USB 3.0 DP projection screen + movieplay (Max volume) |  |

## 五、认证差异提示

### SAME-RE-001 · 限值
- **中国 CCC**: GB/T 9254.1（修改自 CISPR 32:2015）
- **欧盟 CE**: CISPR 32 (EN55032)
- **影响**: 限值一致

### DIFF-ENV-001 · 测试场地
- **美国 FCC**: ANSI C63.4 / C63.10 对场地有额外规定

## 六、测试布置

详见 [shared/test-setup.yaml](../../knowledge/standards/shared/test-setup.yaml)：
- 间距表 D.2
- RGP 要求
- 测试桌材料

## 七、验收条件

- [ ] 环境基线偏移 ≤ 1 dB（暗室指纹）
- [ ] 所有用例完成主分集测试
- [ ] 超标频点全部开问题单（`EMC-YYYY-NNNNN`）
- [ ] 报告初稿通过 `/report` 生成
