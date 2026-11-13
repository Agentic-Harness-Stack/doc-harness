# Release readiness — v0.1.0-alpha

> Agent-prepared readiness record, **not a release approval**. The version/tag,
> public switch, license/legal conclusion, and any external claim require the
> human sign-off below.

- Date (UTC): 2026-11-13
- Base: `main` @ `369cb4af36ea83a7a166b5fc0ac967e60eb4f4cc`
- Open issues: **0** (`GET /search/issues?q=repo:Agentic-Harness-Stack/doc-harness+is:issue+is:open`, 2026-11-13T17:07Z)
- Open PRs: **0 excluding this PR #133** (`GET /pulls?state=open`, same time)
- Agent backlog: **empty** (`#98`, `#107`, `#108`, `#121`, `#124`, `#126`
  closed; `#103` merged, `#119` merged as `#120`)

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
| Docs | **PENDING (release blocker)** | `README.md:14-16`, `docs/reference/cli.md:1-8,72-85`, and `RELEASE-NOTES-v0.1.0-alpha.md:46-47` describe v0.1 as `audit`/`ledger`/`diff` with `review`/`rewrite`/`fix` planned for v0.2, but the built CLI registers `facts`, `claims`, `review`, `rewrite`, `apply` (write path), and `signoff` (`packages/doc-harness-audit/src/doc_harness/audit/cli.py:128-154`). Reconcile the docs with the shipped command set, or gate/remove the commands, before claiming docs ready |
| Review gate | PASS (exact-head records) | Live `GET /repos/Agentic-Harness-Stack/doc-harness/rulesets/26587270` (2026-11-13T16:47Z): `strict_required_status_checks_policy: true`, required contexts `CI gate` + `review-gate`; `commit-lint` runs inside `CI gate` (#116, #132). The documented refresh exceptions and Kilo-warning waiver are not enforced (see Known issues) |
| License/provenance | PENDING release run | `check_licenses.py --dist dist --require-deps` must run on the release commit |
| Changelog/version | HUMAN | `CHANGELOG.md:37` already records `[0.1.0-alpha] - 2026-11-02`; `[Unreleased]` (`:6-35`) has the v0.1 ledger/diff/schema/registry/pilot work and the `apply` write path. `facts`/`claims`/`review`/`rewrite`/`signoff` are shipped but not recorded as v0.1 commands in the changelog; `review`/`rewrite` appear only as planned v0.2 docs, and `facts`/`claims`/`signoff` are undocumented. Decide which entries ship in this alpha, move those under the release entry (or retag), document all shipped commands, and keep the `CITATION.cff:9` version and `pyproject.toml:3` at `0.1.0` consistent |
| Security | PENDING release run | gitleaks/full-history scan before the public switch |
| Release mechanics | PENDING human go | tag, artifacts, SHA256SUMS, SBOM, notes |

## Human gates (blocking v0.1.0-alpha)

1. **Sprint 1 exit sign-off** — RFC-0001 acceptance and the separate ledger
   30-case human acceptance, recorded as
   `docs/process/signoffs/YYYY-MM-DD-rfc-0001.md` and
   `docs/process/signoffs/YYYY-MM-DD-ledger-30-case.md` (packet:
   `docs/process/sprints/sprint-1-signoff-packet.md`; status:
   `docs/process/sprints/sprint-1-status.md`).
2. **Release go/no-go + version/tag** — confirm the existing `0.1.0-alpha`
   record and `0.1.0` package version (or retag), move only the entries that
   ship in this alpha from `[Unreleased]` into the release entry and document
   their commands, then sign
   `docs/process/signoffs/YYYY-MM-DD-release-v0.1.0-alpha.md` with
   `Trust level: S1+`, version/tag, and signed head (checklist:
   `RELEASE-CHECKLIST.md`).
3. **Public switch + license/legal conclusion** — repository visibility, final
   license inventory, external claims.
4. **Publishing path** — trusted publishing/credentials for TestPyPI/PyPI.

## Agent work available after go

- Tag the signed commit; build wheel/sdist from a clean checkout.
- Produce `SHA256SUMS`, SBOM, and the GitHub release body from
  `RELEASE-NOTES-v0.1.0-alpha.md`.
- Run the release checklist gates 1/2/3/5/10/11 on the tag commit and attach
  the CI URL.
- Prepare (not execute) the TestPyPI dry run; publishing stays human-authorized.

## Known issues and gaps

- `audit --validate` can surface an uncaught validation error instead of the
  documented exit code. Track as a post-v0.1 follow-up; the human decides whether
  it blocks this alpha.
- The review-record refresh exceptions documented in
  `PR-ISSUE-SOP.md:192-199` (`diff_hash` for a rebase-only refresh,
  `signed_head_sha` for an administrative signoff commit) and the dated
  Kilo-warning waiver in `MERGE-GUARDIAN.md:56-58` are **not enforced** by
  `scripts/check_review_record.py:12-30,100-107`: unknown fields are dropped and
  `kilo_warning`/`blocking` must be `0`. Treat the Review-gate row as
  exact-head-only until validation is implemented or the exceptions are
  removed. The owner decides whether this blocks the alpha.

## Pre-filled sign-off

- Release owner: `@ralf003`
- Required record: `docs/process/signoffs/YYYY-MM-DD-release-v0.1.0-alpha.md`
  with `Trust level: S1+`
- Version/tag: `v0.1.0-alpha` (confirm the existing `0.1.0-alpha` record)
- Base SHA: `369cb4af36ea83a7a166b5fc0ac967e60eb4f4cc`
- Signed release head/tag commit: __________ (must be the tagged commit)
- Decision: [ ] go  [ ] no-go
- Notes:
