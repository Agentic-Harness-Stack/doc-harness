# Changelog

All notable changes to this project will be documented here.
Format: Keep a Changelog; versioning: SemVer.

## [Unreleased]

### Added

- `facts`: Fact v2 slot graph (entity/metric/value/unit/dimension/time/
  polarity/modality/conditions/context/source).
- `claims`: claim/evidence graph over Fact v2 spans.
- `truth`: read-only grounding and internal-consistency report with T1
  same-metric numeric conflicts, T2 reversed ranges/share percentages, T3
  full-year invalid dates, and T8 candidate fact/claim drift; T4–T7 are
  `not_audited`. No LLM, network, or source write.
- `review --truth`: include the truth report in the read-only review payload.
- `review --lead-packet`: write the read-only LeadPacket handoff; no source write.
- `review`: read-only audit + facts + claims.
- `rewrite`: verified candidate plan/draft with fact/claim drift.
- `signoff` + `apply`: HMAC-signed apply; copy by default, explicit in-place
  with verified backup and atomic replace.
- `apply` writes the verified candidate bytes; Markdown/TXT structure, BOM, and
  CRLF are preserved. DOCX apply writes a copy with tracked changes via
  `docx-revisions`; `--in-place` is refused with `E_DOCX_IN_PLACE`, and
  formatting-only or unsupported-structure candidates fail closed. HTML remains
  fail-closed.
- `doc-harness diff`: read-only source-vs-rewrite drift for protected facts
  (numbers, percentages, dates, units, ranges, negations, modalities,
  conditions, sources) and roadmap markers.
- `doc-harness ledger` and `audit --ledger`: ledger-lite extraction of explicit
  facts with spans; deterministic candidate rules (NUM/DATE/UNIT/NEG/SRC/SPAN).
- Report contract v2 (`schema_version` 2.0.0) with block-aware `SpanV2`
  (`block_id`, offsets, `quote_hash`); v1 reports are read and upcast with
  documented limitations.
- Stable rule registry (45 active rules) with unique IDs, lookup, and fixture
  metadata; `scripts/check_rules.py`.
- Six pilot benchmark cases (`benchmark/public/manifest.json`) with a
  reproducible runner.
- Ten synthetic source/rewrite diff pairs (`benchmark/diff`) with a
  manifest-driven regression test; see `benchmark/diff/README.md`.

### Changed

- `doc-harness-audit` declares `beautifulsoup4` (MIT), so the HTML ingest path
  is the structured one: `h1`–`h6`, `li`, and `blockquote` come back as blocks
  and facts keep their `section_path`. The parser-less fallback is unchanged and
  still used if the import is unavailable.
- `audit --ledger` marks `fact_fidelity` as `partial` instead of
  `not_applicable`; it does not verify truth.
- Schema generation and compatibility checks run in CI; Windows and Linux test
  lanes are both configured.

## [0.1.0-alpha] - 2026-11-02

### Added

- `doc-harness-contracts`: Pydantic models for `AuditReport`, `Issue`, `Span`,
  `L3Proposal`, `NeedsHuman`, and related contracts.
- `doc-harness-audit`: deterministic audit engine and `doc-harness` CLI.
- Roadmap/plan executability detection with L3 proposal + human sign-off.
- Synthetic public smoke suite and benchmark runner.
- CI, tests, Apache-2.0 license, governance baseline.

### Known limitations

- Single-document mode does not perform fact fidelity; `fact_fidelity` is
  `not_applicable`.
- No LLM claim-evidence audit, MCP server, SARIF, or editor integrations.
- Public benchmark and human ratings are not yet published.
- Vendored `tech-deai` rules are Apache-2.0 under the project-owner authorization
  recorded in `NOTICE` for issue #11; public release still requires the license gate.
