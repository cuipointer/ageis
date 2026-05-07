# standards/ — EMC 认证标准知识库

standards-advisor agent 的单一真相源。覆盖 CE / FCC / CCC 三大认证下 RE / RSE / CE / CS / RS 五项测试的标准、限值、方法、布置要求。

## 文件结构

```
knowledge/standards/
├── README.md              ← 本文件
├── index.yaml             ← ① 标准索引（从飞书 sheet 自动生成）
├── matrix.yaml            ← ② 认证 × 测试项 → 适用标准 交叉表
├── discrepancies.yaml     ← ③ 中 / 欧 / 美 差异清单
├── shared/
│   ├── test-limits.yaml   ← 结构化限值
│   ├── test-cases.yaml    ← 结构化测试用例索引
│   └── test-setup.yaml    ← 布置原则、间距、UFA、暗室能力
├── ce/                    ← 欧盟 CE 标准摘要（md）
├── fcc/                   ← 美国 FCC 标准摘要
└── ccc/                   ← 中国 CCC 标准摘要
```

## 更新机制

| 文件 | 更新方式 |
|-|-|
| `index.yaml` | `python3 tools/build_standards_index.py --live` 从飞书 sheet 拉取 |
| `matrix.yaml` | 手工维护，新增测试项时扩展 |
| `discrepancies.yaml` | 手工维护，新发现差异追加 |
| `shared/*.yaml` | 手工维护，docx 更新时同步 |
| `ce/fcc/ccc/**/*.md` | 按需补充，优先现行标准 |

## 数据源

- **飞书 docx** `DrLedxhd2oUdTexqnpkcpIo4nVd` — 手机、平板 EMC 相关标准解读
- **飞书 sheet** `TzRlsqLL8hG4I2t7DDFc968QnPg` — EMC & RSE Test Standard List

## 查询入口

```bash
# 查标准元信息
python3 tools/standards_tool.py lookup EN301489-1
python3 tools/standards_tool.py lookup --cert CCC --test RSE

# 中欧对比
python3 tools/standards_tool.py diff --test RS

# 版本检查
python3 tools/standards_tool.py version --standard EN301489-17 --used v3.1.0
```

也可在 Claude Code 会话中用自然语言询问，standards-advisor 自动路由。

## 版权声明

本知识库仅存储**标准摘要 + 官方链接**。标准原文受版权保护，不存储全文。所有引用必须追溯到原始标准文档。
