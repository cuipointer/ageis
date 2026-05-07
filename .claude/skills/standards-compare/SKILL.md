---
name: standards-compare
description: 对比不同认证体系下的标准差异。当用户询问 "中国 vs 欧盟 XX 差异"、"XX 认证间的等同关系"、"出海某地区需要额外测什么" 时触发。
---

# standards-compare · 认证差异对比

## 何时使用

- "RS 性能判据中欧有什么区别？"
- "RSE 限值在中国和欧盟差异"
- "GB/T 9254.1 等同 CISPR 32 吗？"
- 出海项目评估需要额外测试项

## 用法

```bash
# 按测试项对比
python3 tools/standards_tool.py diff --test RS
python3 tools/standards_tool.py diff --test RSE --dimension 限值

# 按标准号对比等同关系
python3 tools/standards_tool.py diff --standard "GB/T 9254.1"

# 按地区对比（影响哪些测试）
python3 tools/standards_tool.py diff --from CCC --to CE
```

## 查询源

- `knowledge/standards/discrepancies.yaml` — 差异权威库
- `knowledge/standards/index.yaml` — 等同关系字段（`equivalence`）

## 输出格式

```
| 维度 | 中国 CCC | 欧盟 CE | 影响 |
| 性能判据 | BLER<10% GPRS | 无要求 | 国内需额外验证 |
| 限值 | FR1 n41 限值 A | 限值 B | 取严设计 |
```

每条差异必须带 `source_doc_section` 以便溯源。
