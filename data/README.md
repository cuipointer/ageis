# data/ — 数据文件

| 子目录 | 内容 | 是否纳入 Git |
|-|-|-|
| `baselines/` | 暗室背景噪声指纹基线 + 历史记录 | JSON 配置文件是；raw 不是 |
| `schedules/` | 测试计划（周 / 月） | 是 |
| `issues/` | 飞书问题单的本地副本 / 导出 | 否（动态） |
| `stats/` | 统计数据（`priors.yaml` + `observed.yaml`） | `priors.yaml` 是 |
| `twins/` | 虚拟孪生层输出报告 | 聚合报告是；runtime 不是 |

具体 gitignore 规则见根目录 `.gitignore`。
