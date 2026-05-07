# platforms/ — 平台风险画像

每个手机 / 平板平台一个 `<平台代号>.yaml`，记录历史问题频次、高危模块、常用整改措施。

- 由 `case-keeper` 周期聚合 `cases/` 产出
- 供 `test-planner` 生成方案时标注高风险项
- 月度更新（L3 routine，每月 1 号 09:00）
