# cases/ — 案例库

每个案例一个 `CASE-YYYY-MM-NNN-<slug>.yaml` 文件，schema 见 `../schemas/case.yaml`。

- **自动入库**：由 `case-keeper` agent 从闭环问题单生成
- **人工补录**：历史案例回填时人工撰写，需通过 `case-keeper` 一致性校验
- **Git 必检**：PR 必须通过 `knowledge/` 的 hook 校验才能合入
