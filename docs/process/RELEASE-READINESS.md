# Release readiness — v0.1.0-alpha

> Agent-prepared readiness record, **not a release approval**. The version/tag,
> public switch, license/legal conclusion, and any external claim require the
> human sign-off below.

- Date (UTC): 2026-11-13
- Base: `main` @ `369cb4af36ea83a7a166b5fc0ac967e60eb4f4cc`
- Open issues: **0**
- Open PRs: **0** (as of 2026-11-13T00:44Z, excluding this PR #133)
- Agent backlog: **empty** (`#126`, `#108`, `#121`, `#98`, `#124` closed)

## Verified gates

| Gate | Status | Evidence |
|---|---|---|
| Privacy | PASS (private-path/secret scan) | `check_privacy.py` green in CI; `--public` runs only after the public switch and checks the vendor NOTICE/license marker; the public license/provenance check is pending the public switch/release run |
| CI | PASS | main CI gate green at `369cb4a`; Linux 3.11/3.12/3.13 + Windows 3.11/3.13 |
| Contract/schema | PASS | schema v2 export no diff; `check_schema_compat --require-base`; `schema_version` 2.0.0 |
| Tests/coverage | PASS | test suites green in CI at `369cb4a`; coverage contracts ≥90%, audit ≥85%; ruff/format/mypy/import-lint clean. The 2026-11-06 per-suite counts in `RELEASE-CHECKLIST.md` are stale; re-collect them on the release tag |
| Rule registry | PASS | 39 active rules, unique IDs |
| Benchmark | PASS | 6 pilots; 10 synthetic diff pairs; no precision/recall claim |
| Build artifacts | PASS | `uv build --all-packages`; clean-venv wheel install; `doc-harness --version` |
| Docs | PASS | README EN/ZH, CLI reference, runnable quickstart, v0.1/v0.2 claims aligned |
| Review gate | PASS | `review-gate` is a required check in the live `main-protection` ruleset (`26587270`; #132, `369cb4a`); `commit-lint` runs inside `CI gate` |
| License/provenance | PENDING release run | `check_licenses.py --dist dist --require-deps` must run on the release commit |
| Changelog/version | HUMAN | release entry + version consistency decision |
| Security | PENDING release run | gitleaks/full-history scan before the public switch |
| Release mechanics | PENDING human go | tag, artifacts, SHA256SUMS, SBOM, notes |

## Human gates (blocking v0.1.0-alpha)

1. **Sprint 1 exit sign-off** — RFC-0001 acceptance and the separate ledger
   30-case human acceptance, recorded as
   `docs/process/signoffs/YYYY-MM-DD-rfc-0001.md` and
   `docs/process/signoffs/YYYY-MM-DD-ledger-30-case.md` (packet:
   `docs/process/sprints/sprint-1-signoff-packet.md`; status:
   `docs/process/sprints/sprint-1-status.md`).
2. **Release go/no-go + version/tag** — decide `v0.1.0-alpha` and sign
   `RELEASE-CHECKLIST.md`; changelog entry + version consistency.
3. **Public switch + license/legal conclusion** — repository visibility, final
   license inventory, external claims.
4. **Publishing path** — trusted publishing/credentials for TestPyPI/PyPI.

## Agent work available after go

- Tag the signed commit; build wheel/sdist from a clean checkout.
- Produce `SHA256SUMS`, SBOM, and the GitHub release body from
  `RELEASE-NOTES-v0.1.0-alpha.md`.
- Run the release checklist gates 1/3/10 on the tag commit and attach the CI URL.
- Prepare (not execute) the TestPyPI dry run; publishing stays human-authorized.

## Known issue (not a release gate)

- `audit --validate` can surface an uncaught validation error instead of the
  documented exit code. Track as a post-v0.1 follow-up; the human decides whether
  it blocks this alpha.

## Pre-filled sign-off

- Release owner: `@ralf003`
- Version/tag: `v0.1.0-alpha`
- Base SHA: `369cb4af36ea83a7a166b5fc0ac967e60eb4f4cc`
- Decision: [ ] go  [ ] no-go
- Notes:
