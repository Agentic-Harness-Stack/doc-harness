# Schema

`schema/v2/audit-report.schema.json` is generated from
`doc-harness-contracts` (Pydantic v2).

```bash
uv run python scripts/export_schema.py
```

Do not edit generated schema by hand. `schema/v1/` is kept as a historical
artifact; v2 readers accept v1 reports and upcast them. Breaking changes require
an RFC and a major schema version.
