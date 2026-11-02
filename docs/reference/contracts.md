# Report contract

The single source of truth is `doc-harness-contracts` (Pydantic v2). The JSON
Schema at `schema/v1/audit-report.schema.json` is generated.

Core fields:

- `schema_version`
- `report_id`, `created_at`
- `document` (path, genre, audience, purpose, sha256, chars)
- `engine` (name, version, ruleset, mode)
- `verdict` (status, summary, confidence, quadrant, l3_required, signoff)
- `dimensions` (id, status, score, issue_count)
- `issues` (severity, layer, span, evidence, why, fix, confidence, rule_id)
- `l3_proposals` (action, steelman, counterargument, facts_to_preserve, signoff)
- `needs_human`
- `limitations`, `artifacts`

Regenerate:

```bash
uv run python scripts/export_schema.py
```

Compatibility: v1 within schema uses additive changes; breaking changes require
an RFC and a major schema version.
