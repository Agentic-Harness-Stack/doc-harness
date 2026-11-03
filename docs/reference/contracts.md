# Report contract (v2)

The single source of truth is `doc-harness-contracts` (Pydantic v2). JSON Schema
v2 is generated at `schema/v2/audit-report.schema.json`.

Related references: [fact ledger](ledger.md) · [rule registry](rules.md) ·
[rule authoring guide](../guides/rule-authoring.md) · [data policy](../process/DATA-POLICY.md).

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
  `packages/doc-harness-audit/src/doc_harness/audit/rules/registry.json` (see
  [rules.md](rules.md))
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

## v1 to v2 migration

`AuditReport.from_dict()` and `load_report()` accept a `schema_version` that
starts with `1.` and call `upcast_v1()` before validation. The upcast is
best-effort; it does **not** mean the v1 document was re-audited.

| v1 input | v2 result | Limitation |
| --- | --- | --- |
| No `coverage` | One `partial` item per dimension; `not_applicable` stays `not_applicable` | v1 had no coverage contract; `partial` is a migration default, not evidence that the dimension was audited. |
| No `policy` | `llm_enabled` inferred from engine determinism; `privacy=local_only` | v1 did not record fail-on, evidence, waiver, or privacy policy. |
| No `run` | `run_id` copied from `report_id`; engine/ruleset versions copied from `engine`; determinism `D0` or `D2` | v1 did not record seed, prompt hash, input hash, budget, or degraded state. |
| Missing issue `fingerprint` | Deterministic SHA-256 prefix over dimension/severity/title/why/rule_id | The v2 fingerprint is generated, not a stable historical identity. |
| Missing issue lifecycle | `status="open"` | No first/last-seen history exists for v1 issues. |
| Existing span | Kept, marked `span_quality="degraded"`, `quote_hash` generated if absent | v1 spans have no block id, section path, or table cell. |
| P0 without a span | Degraded empty span plus `Evidence(type="human", ref="v1-upcast")` | The location is not recoverable; the issue still requires review. |
| P0 without evidence | Human evidence marker | The marker records migration, not factual support. |

Compatibility rules:

- v2 readers accept v1; v1 readers cannot read v2.
- `schema/v1/` is a historical artifact, not a supported output target.
- Migration output must not be used to claim that a v1 report had v2 coverage,
  policy, run provenance, or exact locations.
- Breaking changes after v2 require an RFC and a major schema version.

Regenerate:

```bash
uv run python scripts/export_schema.py
```
