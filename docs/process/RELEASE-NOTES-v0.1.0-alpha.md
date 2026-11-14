# Draft release notes — v0.1.0-alpha

> Draft. The version/tag, release date, public switch, and any external claim
> require a human decision. Use with `docs/process/RELEASE-CHECKLIST.md`.

## Summary

Doc-Harness is a deterministic audit tool for Chinese technical documents. It
finds parts that look professional but do not work: unexecutable plans, missing
required content, weak writing, and protected facts that drift in a rewrite.

v0.1.0-alpha ships **audit**, **ledger**, **diff**, **facts**, **claims**,
**review**, **rewrite**, **apply**, and **signoff**. It is local-first: no network
and no LLM in the default path. It never rewrites the source unless `apply
--in-place` is explicit and signed.

## Included

- `doc-harness audit`: deterministic document audit with P0/P1/P2 findings and
  L3 rewrite proposals for major rework.
- `doc-harness ledger` and `audit --ledger`: ledger-lite extraction of explicit
  facts (numbers, percentages, dates, units, negations, modalities, conditions,
  sources) with spans and deterministic candidate rules.
- `doc-harness diff`: read-only source-vs-rewrite drift for protected facts and
  roadmap markers.
- `doc-harness facts`: Fact v2 slot graph (entity/metric/value/unit/time/
  polarity/modality/conditions/context/source).
- `doc-harness claims`: claim/evidence graph over the Fact v2 spans.
- `doc-harness review`: audit + facts + claims, read-only.
- `doc-harness rewrite`: verified candidate plan/draft and fact/claim drift,
  read-only.
- `doc-harness apply` / `signoff`: HMAC-signed apply, copy by default, explicit
  in-place with backup; DOCX copy with Track Changes; HTML fail-closed.
- Report contract v2 (`schema_version` 2.0.0) with block-aware spans; v1 reports
  are accepted and upcast with documented limitations.
- Stable rule registry (39 active rules) and a manifest-driven 10-pair diff
  regression set.
- Public pilot benchmark: 1 smoke + 6 pilot cases (synthetic, licensed).
- Linux (3.11/3.12/3.13) and Windows (3.11/3.13) CI.

## Install and quickstart

```bash
uv sync --all-packages --locked
uv run doc-harness audit examples/quickstart/sample.md --genre proposal
uv run doc-harness ledger examples/quickstart/sample.md --format markdown
uv run doc-harness diff examples/quickstart/before.md examples/quickstart/after.md
```

See `docs/guides/quickstart.md` for the walkthrough and exit codes.

## Limits

- Ledger-lite extracts and flags; it does not verify truth, freshness, or source
  quality.
- HTML apply is fail-closed; DOCX tables/comments/complex fields are fail-closed
  rather than silently degraded. MCP/SARIF/HTML reports are not shipped.
- PDF is read-only and not implemented; PPTX/XLSX are out of scope.
- The public benchmark is synthetic and small; no precision/recall, SOTA, or
  production-readiness claim.
- Windows support is tested in CI; some tools still need the repository venv.

## Known issues / next

- `audit --validate` can surface an uncaught validation error instead of the
  documented exit code (tracked for a follow-up).
- Full argument audit, document-type packs, and the 30/300-case benchmark remain
  future work.

## License

- Code: Apache-2.0.
- Documentation: CC BY 4.0 (see `LICENSE-docs`).
- Public benchmark cases: CC-BY-4.0 with provenance recorded in the manifest.

## Verification for the release

Run the gates in `RELEASE-CHECKLIST.md` on the signed tag; attach the CI run URL
and the signed checklist to the release.
