---
name: standards-lookup
description: 检索 EMC 标准与限值。当用户询问"XXX 认证的 XXX 测试用什么标准"、"XX 限值是多少"、"XX 标准覆盖哪些测试项"时触发。支持按标准号、按认证+测试项、按测试项单独查询。
---

# standards-lookup · 标准检索

## 何时使用

- 用户问 "CE 认证 LTE 的 RSE 限值是哪份标准？"
- 用户问 "EN 301489-52 覆盖哪些测试？"
- 用户问 "手机 CCC 认证需要跑哪些测试？"
- `test-planner` 生成方案前查询适用标准

## 用法

```bash
# 按标准号查
python3 tools/standards_tool.py lookup --standard EN301489-1

# 按 (认证, 测试项) 查
python3 tools/standards_tool.py lookup --cert CE --test RSE

# 按测试项跨认证查
python3 tools/standards_tool.py lookup --test RS

# 按制式查
python3 tools/standards_tool.py lookup --applies-to LTE
```

## 查询源

优先级：
1. `knowledge/standards/index.yaml` — 元信息
2. `knowledge/standards/matrix.yaml` — 认证 × 测试项
3. `knowledge/standards/shared/test-limits.yaml` — 结构化限值
4. `knowledge/standards/<cert>/<std>.md` — 详细摘要

命中后必须返回：`standard_id / version / status / 适用制式 / URL / 摘要 md 路径`
