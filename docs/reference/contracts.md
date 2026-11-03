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
  fingerprint, lifecycle status, first/last seen); `rule_id` resolves through
  `rules/registry.json` (see [rules.md](rules.md))
- `l3_proposals` (action, steelman, counterargument, facts_to_preserve, signoff)
- `needs_human`, `limitations`, `artifacts`

## Span v2 (block-aware)

`Span.start` / `Span.end` are code-point offsets into the extracted document
text (not the scanner's joined text). A v2 span also carries:

- `block_id`: stable id derived from block type, section path, normalized text,
  and occurrence ordinal. Re-parsing the same file yields the same id.
- `block_offset_start` / `block_offset_end`: code-point offsets inside the
  block's visible text.
- `quote_hash`: SHA-256 prefix over the quoted text after collapsing whitespace;
  it detects silent text drift even when offsets move.
- `section_path`: heading ancestry, including the heading itself for headings.
- `table_cell`: `r{row}c{col}` for table cells (docx tables are subdivided).
- `span_quality`: `exact` only when the block and offsets were located.

When a block cannot be anchored to the rendered text, the span must be
`degraded` with an empty `block_id`; engines must not fabricate offsets. docx
comments and tracked revisions are read with lxml from `comments.xml` and
`w:ins`/`w:del` and appended as `comment` / `revision` blocks; their Word-level
anchors are approximate because OOXML exposes no text offset. Issue-list
truncation is reported through `coverage.truncated`.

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
