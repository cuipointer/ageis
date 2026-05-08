# 美国 FCC 认证 · {test} 测试方案

> **模板版本**：v1.0（Sprint 4）

---

## 一、测试概要

- 产品形态：**{product}**
- 认证目标：**FCC（美国）**
- 测试项：**{test}**
- 生成日期：{date}

## 二、适用标准（FCC 专项）

- **FCC Part 15**（15B 子部）— CE / RE 限值
- **ANSI C63.4** — 通用测试方法
- **ANSI C63.10** — 非许可设备筛面要求（**X/Y/Z 三面**）

## 三、限值要点

FCC Part 15.109 / 15.107 下 Class B 设备限值（详 shared/test-limits.yaml）。

## 四、测试布置（FCC 专属）

- **筛面规则**（ANSI C63.10 §6.3.2）：
  - 充电器/数据线双供：1 供测下天线 + 第 3 根；2 供测上天线 + 第 4 根
  - 必测 X/Y/Z 三面
- RSE 需加充电器 + 耳机（如有 3.5 孔）

## 五、专项关注点（FCC 差异）

- 测试距离规则与 CE 不完全等同（C63.4 自有要求）
- 可能需要授权 TCB（Telecommunication Certification Body）做认证

## 六、测试用例

参考 [shared/test-cases.yaml](../shared/test-cases.yaml) + 筛面衍生用例。

## 七、验收条件

- [ ] 完成 X/Y/Z 三面测试
- [ ] 充电器/数据线双供配对全覆盖
- [ ] 超标频点开问题单
- [ ] 报告含 FCC ID 占位
