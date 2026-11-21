# CI and release gates

> **v8 supersession:** the unified approval, review-evidence, required-check and merge rules are in [UNIFIED-AGENT-WORKFLOW.md](UNIFIED-AGENT-WORKFLOW.md). Where this file conflicts, that file wins.

Status: v0.1 baseline. Coverage measured 2026-11-05; the performance gate
measures audit latency locally (0.34 s for ~50k chars, 5 s budget). PR
wall-clock timing is not yet measured (3–5 minute target, 8-minute hard ceiling).

## Current PR jobs

| Job | Purpose | Blocking |
|---|---|---|
| `pr-title` | Conventional Commits title | yes |
| `dco` | `Signed-off-by` on every non-merge commit | yes |
| `privacy` | tracked private paths, absolute local paths, secret patterns | yes |
| `license` | vendor NOTICE, public case license/provenance, GPL/AGPL dependency markers, wheel/sdist contents | yes |
| `pr-size` | 400/800 line budget; `size:justified` / `size:atomic` / one-time `size:bootstrap` | yes |
| `commit-lint` | Conventional Commits on every commit (rebase merge preserves them) | **live** (#116), aggregated under `CI gate` |
| `review-gate` | exact-head `review-record: v1`, A6/A7, Kilo C/W, blocking=0 | **live** (#132, `369cb4a`); required ruleset check |
| `test (ubuntu 3.11/3.12/3.13; windows 3.11; windows 3.13 on main)` | ruff, format check, mypy, import-linter, gate tests, per-package coverage, schema drift/compatibility, benchmark, performance, build, wheel smoke | yes |
| `CI gate` | stable aggregation check | yes |

`CI gate` and `review-gate` are the current required checks in the active
`main-protection` ruleset (`26587270`); `Kilo Code Review` is advisory.
`commit-lint` is live under `CI gate` (#116). Do not require every matrix job
name directly; renaming a job would silently break protection.

## Planned jobs

| Job | Purpose | Notes |
|---|---|---|
| `quality` | lint/format/type/import-linter/schema in one fast job | split from `test` |
| `dependency-audit` | pip-audit on runtime dependencies | non-blocking for 3 PRs, then required |
| `secret-scan` | gitleaks full history | rotate first, then clean |
| `docs` | `mkdocs build --strict` | add mkdocs.yml first |
| `coverage` | combine matrix, ratchet thresholds | baseline first |

Build, wheel smoke, benchmark, and the performance gate already run inside the
`test` matrix job; they do not need separate jobs yet.

## Branch protection

The active `main-protection` ruleset (id `26587270`) requires a PR, strict
`CI gate` + `review-gate`, linear history, and blocks force-push/deletion.
It uses **0 approvals** under the agent review gate; see `MERGE-GUARDIAN.md`.
The repository currently allows **rebase merges only** (squash is disabled).
Conversation resolution and a merge queue are the next hardening steps;
`review-gate` wiring is live (#132, `369cb4a`).

## Coverage

Current gates (2026-11-05): contracts ≥90%, audit ≥85%; coverage is
package-scoped and `_vendor` is omitted. Measured locally on 2026-11-05:
contracts 97%, audit 91% (per-package gates; combined totals differ). The
earlier ~69% baseline is historical.

1. Keep per-package gates green.
2. Add a combined matrix coverage report when the job split is stable.
3. Ratchet upward only; never lower a threshold to merge. Fix or split instead.

## Architecture gates

`import-linter` currently enforces:

- `doc_harness.contracts` must not import `doc_harness.audit`.
- `doc_harness.audit` must not import `mcp`.
- Layers: `doc_harness.audit` -> `doc_harness.contracts`.

## History hygiene

`.coverage` must never be tracked. Before a public release, verify no
`.coverage` blob remains reachable in history (`git log --all -- .coverage`); if
present, rewrite history before publishing and record the policy in the release
checklist.

## Supply chain

- Dependabot weekly; group minor/patch; majors separate.
- `pip-audit` for runtime dependencies; `gitleaks` for secrets.
- CodeQL, dependency-review, Scorecard only when public or GHAS is available.
- Pin Actions by SHA once Dependabot grouping is stable; keep version comments.
- Least privilege: `contents: read`; release adds `id-token: write` only.

## Release (planned)

- release-please with Conventional Commits and the configured merge method
  (currently rebase).
- Version consistency check across root, packages, `__version__`, `CITATION.cff`.
- TestPyPI dry run -> PyPI Trusted Publishing -> sigstore -> GitHub Release.
- Attach wheel, sdist, SBOM, SHA256SUMS, `.sigstore.json`.
- Public release requires `python3 scripts/check_licenses.py --dist dist --require-deps`
  plus a current [license inventory](LICENSE-INVENTORY.md).

## Performance budget

- PR hot cache: 3–5 minutes.
- PR cold cache: <8 minutes.
- CodeQL, lychee, full benchmark, LLM eval: nightly/main only, not PR blocking.

## If only five things

1. Require `CI gate` when branch protection is available.
2. Keep coverage gates green; add combined matrix coverage.
3. Enforce import-linter and Ruff TID.
4. Add release workflow with TestPyPI/PyPI/sigstore/SBOM.
5. Add supply-chain baseline: Dependabot groups, pip-audit, gitleaks, SHA pinning.
