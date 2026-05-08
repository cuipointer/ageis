# 全项目 EMC 测试周报 · 2026-05-04 → 2026-05-08

**生成**：`tools/test_planner.py report --period 2026-05-04,2026-05-08`  
**日期**：2026-05-08  

---

## 一、问题单汇总

- 本期变更总数：**2**

### 状态分布

| 状态 | 数量 |
|-|-|
| 已关单 | 2 |

### 优先级分布

- P0: 1
- P1: 1

### 按测试项

- RE: 2

## 二、本期关单问题单

| 问题单 | 频段 | 超标 dB | 优先级 |
|-|-|-|-|
| `EMC-2026-00001` | 2400-2500 MHz | 6 | P1 |
| `EMC-2026-00002` | 1575 MHz GPS L1 | 3 | P0 |

## 三、本期新入库案例

- **CASE-2026-05-001** AS2 后摄 Wide 预览 WiFi 2.4G 全频段 Desense 4~7 dB，OIS Driver IC 宽带  [knowledge/cases/CASE-2026-05-001-AS2-RC-WiFi24-OIS.yaml](knowledge/cases/CASE-2026-05-001-AS2-RC-WiFi24-OIS.yaml)
- **CASE-2026-05-002** O3 LTE B28 Normal 主分集 3~5 dB 同步偏低，无线充弹片下方电源平面泄露，并联低频滤波解决  [knowledge/cases/CASE-2026-05-002-O3-LLB-charger-wireless.yaml](knowledge/cases/CASE-2026-05-002-O3-LLB-charger-wireless.yaml)
- **CASE-2026-05-003** O11U GPS L1 DDR 场景 3 dB 恶化（严重），BOT 面 PMIC 屏蔽罩顶部开窗辐射泄露，取消开窗改版  [knowledge/cases/CASE-2026-05-003-O11U-GL1-shield-aperture.yaml](knowledge/cases/CASE-2026-05-003-O11U-GL1-shield-aperture.yaml)

## 四、标准引用命中率

本期问题单中引用 SOP / 标准的占比将在下版实装。

## 五、观察与建议

- （自动汇总 + 人工补充）
