# Sprint 2 · standards-advisor 数据底座交付报告

| 项 | 值 |
|-|-|
| 日期 | 2026-05-07 |
| Sprint | Sprint 2 · 基础能力扩展（提前落地 standards 域） |
| 结论 | ✅ 数据底座与查询工具就绪，Agent 可用 |

## 交付物

### 数据层（knowledge/standards/）

| 文件 | 规模 | 来源 | 状态 |
|-|-|-|-|
| `index.yaml` | 64 条标准 / 26 现行 / 23 废止 / 15 未知 | 自动生成自飞书 sheet | ✅ |
| `matrix.yaml` | 认证 × 测试项 × 适用标准 | 手工映射（docx + sheet） | ✅ |
| `discrepancies.yaml` | 12 条差异（中/欧/美） | 从 docx callout 抽取 | ✅ |
| `shared/test-limits.yaml` | RE/CE/RSE/RS/CS 结构化限值 | docx §2.1-§2.5 | ✅ |
| `shared/test-cases.yaml` | 全测试项用例索引 | docx 用例表 | ✅ |
| `shared/test-setup.yaml` | 布置原则/暗室/UFA | docx + 表 D.2 | ✅ |
| `ce/*.md` | EN301489-1, CISPR 32 摘要 | docx | ✅（2/多） |
| `fcc/fcc-part-15.md` | FCC Part 15 摘要 | sheet + docx | ✅ |
| `ccc/gb-t-9254-1.md, gb-t-22450-1.md` | CCC 核心标准摘要 | docx | ✅（2/多） |
| `CCC-verification.md` | 23 条废止标准核实清单 | sheet + 推断 | ✅ |

### 工具层

| 文件 | 功能 |
|-|-|
| `tools/build_standards_index.py` | 从飞书 sheet 生成 index.yaml；支持 `--live --diff` |
| `tools/standards_tool.py` | 命令行查询：lookup / diff / version / audit |

### Agent / Skill 层

| 位置 | 状态 |
|-|-|
| `.claude/agents/standards-advisor.md` | ✅ 正式版（非 stub） |
| `.claude/skills/standards-lookup/SKILL.md` | ✅ |
| `.claude/skills/standards-compare/SKILL.md` | ✅ |
| `.claude/skills/standards-version-check/SKILL.md` | ✅ |

## 端到端验证

| 命令 | 验证 | 结果 |
|-|-|-|
| `lookup --standard EN301489-1` | 按标准号精确 / 模糊查 | ✅ 返回 3 条同前缀匹配 |
| `lookup --cert CE --test RSE` | 交叉矩阵 | ✅ 返回 6 限值 + 2 方法 |
| `lookup --test RS` | 跨认证 | ✅ 返回 CE + CCC 全配置 |
| `lookup --applies-to LTE` | 按制式 | ✅ 5 条命中 |
| `diff --test RS` | 差异过滤 | ✅ 返回 8 条相关条目（RSE/RS/CS） |
| `version --standard EN301489-17 --used v3.1.0` | 版本对比 | ✅ 正确识别滞后 |
| `audit` | 废止 / 未知 / 引用缺失 | ✅ 23 废止 / 15 未知 / 5 引用缺失 |

## 关键发现

### 1. CCC 标准"废止"问题

sheet 中 23 条 CCC 标准标"废止"，但 docx 仍引用。建议核实规则：

- `GB xxx` → 大概率已由 `GB/T xxx` 替代
- `CISPR 22` → `CISPR 32 (2015)` 继承
- `CISPR 24` → `CISPR 35 (2016)` 继承

具体核实见 `knowledge/standards/CCC-verification.md`。

### 2. matrix 引用缺失

`audit` 发现 5 个在 matrix.yaml 中引用但 index.yaml 缺失的标准：

- `EN301511`、`EN301908-1`、`EN300328`、`EN301893`、`EN300440`
- `EN302502`、`ITU-R SM329`（已在 sheet 但部分 ID 格式差异）

说明：sheet 中有些标准因表格合并显示问题没有被 build_index 捕获。Sprint 2 末补一轮手工填充。

### 3. 中欧美关键差异（12 条）

重点关注：

- **DIFF-RS-001**（GSM GPRS 环回 BLER）— 出国内项目额外验证
- **DIFF-RS-002**（WCDMA/LTE/NR 语音 RXQUAL）— 出欧项目额外验证
- **DIFF-RSE-001~005**（RSE 限值差异）— 认证决策关键输入

## Sprint 2 剩余项

- [ ] 补齐 5 个引用缺失的 EN 标准到 index.yaml
- [ ] 扩展 ce/fcc/ccc 下的标准摘要 md（当前仅 5 个关键标准，目标覆盖 20 个现行标准）
- [ ] CCC 废止核实（建议 1-2 周内完成，需要认证工程师参与）
- [ ] L3 routine 注册（季度版本扫，cron `0 9 1 */3 *`）
- [ ] 与 test-planner / case-keeper 联动（Sprint 3 启动）

## 下一步（Sprint 3）

- test-planner：调用 `standards_tool.py lookup` 生成方案
- case-keeper：案例入库时调用 `standards_tool.py version` 校验 sop_refs
- rectify-advisor：整改方案引用时附带标准链接
