# Report contract (v2)

The single source of truth is `doc-harness-contracts` (Pydantic v2). JSON Schema
v2 is generated at `schema/v2/audit-report.schema.json`.

Core fields:

- `schema_version` (`2.0.0`)
- `report_id`, `created_at`
- `document` (path, genre, audience, purpose, sha256, chars)
- `engine` (name, version, ruleset, mode)
- `verdict` (status, summary, confidence, quadrant, l3_required, signoff)
- `dimensions` (id, status, score, issue_count)
- `coverage` (per dimension: audited/partial/not_audited/skipped/not_applicable,
  scope, truncated, reason)
- `policy` (version, fail_on, require_evidence_for, waiver file, LLM, privacy)
- `run` (run_id, engine/ruleset/profile/model versions, prompt hash, seed, input
  SHA256, budget, degraded, determinism class)
- `issues` (severity, layer, span, evidence, why, fix, confidence, rule_id,
  fingerprint, lifecycle status, first/last seen)
- `l3_proposals` (action, steelman, counterargument, facts_to_preserve, signoff)
- `needs_human`, `limitations`, `artifacts`

Invariants:

- P0 requires a span and evidence.
- `not_audited` cannot produce `pass`.
- v1 reports are accepted by the v2 reader and upcast with documented limitations
  (degraded spans, generated fingerprints, default policy/run).

Regenerate:

```bash
uv run python scripts/export_schema.py
```

Compatibility: v2 readers accept v1; v1 readers cannot read v2. Breaking changes
after v2 require an RFC and a major schema version.

## Fact ledger (ledger-lite, schema 1.0.0)

`FactLedger` is a separate contract from the audit report:

- `FactLedger`: `schema_version`, `ledger_id`, `created_at`, `document`,
  `facts`, `counts`, `limitations`.
- `Fact`: `fact_id`, `type` (`number`, `date`, `unit`, `percentage`, `range`,
  `negation`, `modality`, `condition`, `source`), `text`, `normalized`, `span`,
  `source`, `protected`, `note`.
- `Source`: `kind` (`none`, `inline`, `document`, `url`, `citation`,
  `attribution`, `vague`), `locator`, `note`.

A ledger records what the document explicitly says. It does **not** judge truth,
freshness, or source quality. `fact_id` is a stable hash of type, normalized
value, span, and text, so repeated extraction of the same document is stable.

`doc-harness ledger <file>` writes this contract as JSON or Markdown.
`doc-harness audit <file> --ledger` sets `fact_fidelity=partial` and records the
ledger scope in `coverage` and `limitations`; it does not claim fidelity passed.
Only unsourced numeric claims are checked in this slice. The issue #7 rule
families (DATE/UNIT/NEG/SRC/SPAN) are not included yet.
