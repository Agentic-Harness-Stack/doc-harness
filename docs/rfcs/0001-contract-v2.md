# RFC-0001: Contract v2

- Status: accepted for Sprint 1
- Date: 2026-11-03
- Owners: Contracts
- Issues: #4, #5, #7, #8

## Problem

Schema v1 has no way to state:

- what was actually audited (`fact_fidelity=not_applicable` reads like "passed");
- which policy produced the verdict (fail-on, evidence requirements, waivers, LLM/privacy);
- which rules/model/prompt produced the report;
- where a finding sits at block/table/comment level;
- whether a finding is new, fixed, waived, or a false positive.

## Decision

Add to `AuditReport`:

- `coverage`: per-dimension status (`audited/partial/not_audited/skipped/not_applicable`),
  scope, truncation, reason.
- `policy`: version, `fail_on`, `require_evidence_for`, waiver file, LLM enabled,
  privacy mode.
- `run`: run ID, engine/ruleset/profile/model versions, prompt hash, seed, input
  SHA256, budget, degraded flag, determinism class D0/D1/D2.
- `Span` v2: `block_id`, intra-block offsets, quote hash, section path, optional
  table cell, `span_quality` exact/degraded.
- `Issue`: `fingerprint`, lifecycle `status`, `first_seen`, `last_seen`.
- `schema_version` is `2.0.0`.

Invariants:

1. A P0 issue must have a span and evidence.
2. A dimension with `not_audited` cannot produce `pass`.
3. v1 reports are accepted by the v2 reader and upcast:
   - coverage -> `not_applicable`/`partial`;
   - issue fingerprint/status -> generated/open;
   - P0 without a span -> degraded span + human evidence marker;
   - missing run/policy -> defaults.
   Upcast limitations are documented; it is not a claim that v1 was audited.

## Alternatives

- Keep v1 and add optional fields: rejected because coverage/policy/run change the
  meaning of `pass`; silent omission would repeat the current bug.
- Store coverage only in prose: rejected because it cannot be validated or consumed
  by CI/MCP.

## Compatibility

- v1 readers cannot read v2; v2 readers accept both.
- `schema/v1/` remains as a historical artifact; `schema/v2/` is generated.
- A breaking change after v2 requires a new RFC and major schema version.

## Tests

- Contract tests for P0 span/evidence and `not_audited` -> pass.
- v1 fixture upcast test.
- Schema generation diff is clean in CI.
- Determinism projection: two runs differ only in IDs/timestamps.
