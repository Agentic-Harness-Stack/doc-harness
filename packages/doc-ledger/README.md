# doc-ledger（规划中）

Doc-Harness 的事实与 claim 台账包。

职责：

- 抽取数字、日期、单位、区间、否定、情态、条件、来源、风险、表格单元格、代码、链接。
- 给每条事实稳定 ID、span、来源、口径、保护级别。
- 建立 claim → evidence 映射，标 `supported / partially_supported / unsupported / needs_source / needs_author_decision`。
- 支持 A0–A3 授权等级与 change log。
- 做跨节一致性：术语、编号、指标口径、时间线、责任归属。

v0.1 由 `doc-audit` 内置的 `verify_fidelity.py` 承担最小保真校验；本包在 Sprint 1 独立。
