# doc-mcp（规划中）

Doc-Harness 的 MCP server。复用官方 `mcp` Python SDK v2 / FastMCP 4，不自造协议。

计划工具：

- `audit_document`
- `build_fact_ledger`
- `check_fidelity`
- `audit_argument`
- `check_genre_compliance`
- `diagnose_ai_tells`
- `propose_rewrite`（显式提案，默认不覆盖原文）

设计原则：

- 审计与改写分离；默认只读。
- 每个问题带 span、evidence、severity、confidence、needs_human。
- L3 只提交提案，需人工签核。
- 异步任务 + artifact store；版本化规则/模型/报告。
