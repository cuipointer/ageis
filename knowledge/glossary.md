# 术语表（单一真相源）

> 全项目术语、缩写、俗称的权威定义。新增术语必须先加入本表再使用。

## EMC 基础

| 术语 | 全称 / 中文 | 说明 |
|-|-|-|
| EMC | Electromagnetic Compatibility / 电磁兼容 | 设备在电磁环境中正常工作且不对他者产生过量干扰的能力 |
| RE | Radiated Emission / 辐射发射 | 设备向空间辐射的电磁能量 |
| CE | Conducted Emission / 传导发射 | 设备通过电源线传出的干扰 |
| RS | Radiated Susceptibility / 辐射抗扰 | 设备抵抗外部电磁场的能力 |
| CS | Conducted Susceptibility / 传导抗扰 | 设备抵抗电源线注入干扰的能力 |
| RSE | Radiated Spurious Emission / 辐射杂散发射 | 设备无意发射的杂散信号 |
| Desense | De-sensitization / 灵敏度恶化 | 接收机灵敏度下降现象 |
| SOP | Standard Operating Procedure / 标准操作规程 | 结构化的排查 / 测试步骤 |

## 射频相关

| 术语 | 说明 |
|-|-|
| MIPI | Mobile Industry Processor Interface，移动设备处理器接口 |
| SSC | Spread Spectrum Clocking，展频 |
| LPM | Link Power Management，USB 低功耗管理 |
| TTFF | Time To First Fix，GPS 首次定位时间 |
| C/N0 | Carrier-to-Noise density ratio，GPS 载噪比 |
| OSC | Oscillator，振荡器 / 系统时钟 |
| PMIC | Power Management IC，电源管理芯片 |
| DDR | Double Data Rate，内存接口 |

## 框架专属

| 术语 | 说明 |
|-|-|
| 最小可用版 / MVP | Minimum Viable Product，能跑通完整价值链路的最小功能集 |
| 三要素 | 干扰源 / 受扰体 / 耦合路径 |
| 特征包 | `diagnose-desense` 处理的结构化输入（`knowledge/schemas/feature-pack.yaml`） |
| 闭环入库 | 问题单关单 → 自动结构化为案例写入 `knowledge/cases/` |
| 孪生 | 物理资源在数字空间的行为与状态映射 |
| 先验分布 | 无历史数据时由专家经验给出的概率分布估计 |
| Loop | 周期性自动任务（L1 分钟 / L2 日度 / L3 周月） |
| Hook | Claude Code 工具执行前后触发的事件钩子 |
| Routine | Claude Code 在 claude.ai 托管的跨会话定时 Agent |

## 测试场景代码

| 代码 | 说明 |
|-|-|
| normal | 正常模式，基线参考 |
| lcd | 屏幕显示相关 |
| ddr | 内存负载相关 |
| video | 视频播放相关 |
| vib | 马达振动相关 |
| fc | 前摄（Front Camera） |
| rc | 后摄（Rear Camera） |
| charger | 充电相关 |
| usb | USB 3.0 连接 |

## 频段代码

| 代码 | 频段 | 敏感度 |
|-|-|-|
| W24 | WiFi 2.4G（2412-2484 MHz） | -82 ~ -90 dBm |
| W5 | WiFi 5G（5150-5850 MHz） | -76 ~ -84 dBm |
| LLB | LTE Low Band（700-960 MHz） | -94 ~ -102 dBm |
| LMB | LTE Mid Band（1800-2170 MHz） | -94 ~ -102 dBm |
| LHB | LTE High Band（2300-3700 MHz） | -94 ~ -102 dBm |
| GL1 | GPS L1 / BDS B1（1561-1606 MHz） | -140 ~ -150 dBm |
| GL5 | GPS L5 / BDS B2a（1176 MHz） | -140 ~ -150 dBm |
