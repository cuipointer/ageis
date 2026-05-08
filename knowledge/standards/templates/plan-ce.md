# 欧盟 CE 认证 · {test} 测试方案

> **模板版本**：v1.0（Sprint 4）
> **模板用途**：CE 认证项目的测试方案初稿
> **生成变量**：`{product}` `{test}` `{date}`

---

## 一、测试概要

- 产品形态：**{product}**
- 认证目标：**CE（欧盟）**
- 测试项：**{test}**
- 生成日期：{date}

## 二、适用标准（CE 专项）

参考 [knowledge/standards/matrix.yaml](../matrix.yaml) 中 `{test}.CE` 段。

主要标准族：
- **EN 301 489 系列**（通用 EMC）
- **CISPR 32 / EN 55032**（发射限值，B 级设备）
- **CISPR 35 / EN 55035**（抗扰度要求）
- **CISPR 16-x-x**（测量方法）
- **IEC 61000-4-x**（抗扰度专项方法）

## 三、限值要点

详见 [shared/test-limits.yaml](../shared/test-limits.yaml)。CE 认证手机/平板按 **B 级限值**。

## 四、测试布置

参考 [shared/test-setup.yaml](../shared/test-setup.yaml) + CE 专属要求：
- 暗室：SAC（<1 GHz）/ FAR 或 FSOATS（>1 GHz）
- RGP 要求：方法 1 垂直 RGP，0.4 m 距离
- 桌面：1.5m×1.0m 非导电

## 五、专项关注点（CE 差异）

从 [discrepancies.yaml](../discrepancies.yaml) 读相关 DIFF 条目：
- 对于 RS/CS：需额外检验 WCDMA/LTE/NR 下行 RXQUAL ≤ 3（CE 特有）
- 对于 RSE：测试频率上限与 CCC 不完全一致

## 六、测试用例

详见 [shared/test-cases.yaml](../shared/test-cases.yaml) `{test}` 段。

## 七、验收条件

- [ ] 环境基线偏移 ≤ 1 dB
- [ ] 所有 CE 适用用例完成主分集测试
- [ ] 超标频点开问题单 `EMC-YYYY-NNNNN`
- [ ] 报告通过 `/report` 生成并核对 CE 标准引用
- [ ] 认证工程师 review 后签字

## 附录

- 授权实验室信息：待团队补充
- 认证时间节点：待项目经理补充
