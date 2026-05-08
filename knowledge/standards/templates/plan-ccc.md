# 中国 CCC 认证 · {test} 测试方案

> **模板版本**：v1.0（Sprint 4）

---

## 一、测试概要

- 产品形态：**{product}**
- 认证目标：**CCC（中国）**
- 测试项：**{test}**
- 生成日期：{date}

## 二、适用标准（CCC 专项）

- **GB/T 9254.1**（修改自 CISPR 32:2015，手机/平板 RE/CE 主标准）
- **GB/T 22450.1**（GSM 性能判据）
- **YD/T 系列**（WCDMA/LTE/NR 专项）
- **GB/T 17626 族**（抗扰度，对应 IEC 61000-4-x）
- **GB/T 6113 族**（测量方法，等同 CISPR 16-2-x）

⚠️ 多条旧号（`GB xxx`）已被 `GB/T xxx` 替代，见 [CCC-verification.md](../CCC-verification.md)。

## 三、限值要点

与 CE 基本一致（GB/T 9254.1 无重大修改自 CISPR 32），详见 [shared/test-limits.yaml](../shared/test-limits.yaml)。

## 四、测试布置

与 CE 共用 [shared/test-setup.yaml](../shared/test-setup.yaml)。

## 五、专项关注点（CCC 差异）

从 [discrepancies.yaml](../discrepancies.yaml) 读相关 DIFF 条目：
- **RS**：GSM 收信机 GPRS/EGPRS 环回 BLER < 10%（CCC 特有，CE 无）
- **RSE**：
  - 测试频率上限 = max(12750 MHz, 工作频率 × 5)
  - FR1 n41 / FR2 限值有别于 CE

## 六、测试用例

参考 [shared/test-cases.yaml](../shared/test-cases.yaml)。

### 国内版样机特殊规则

- RSE 不加充电器测试
- 只测 Y 面（相对 FCC 三面精简）
- NR SA 仅测下天线 + 不锁天线

## 七、验收条件

- [ ] 验证 CCC 标准引用基线（非废止号）
- [ ] 国内版样机按精简规则执行
- [ ] 超标频点开问题单
- [ ] 报告符合 SRRC / 认证实验室要求
