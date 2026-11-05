> Status snapshot, **not a sign-off**. This page records the Sprint 1 exit-gate
> evidence and open human decisions so a maintainer can close the sprint. It
> does not accept the gate.

# Sprint 1 status: contracts v0.2 + ledger-lite + CI

Date: 2026-11-05
Baseline: `origin/main` @ `56f7b79`

## Exit gate

PLAN defines the gate as: RFC-0001 accepted; schema v2 generated;
contract/golden/CI gates green; ledger fixtures 30/30; stable rule IDs; 6 pilot
cases; license status explicit.

| Gate | Status | Evidence |
|---|---|---|
| RFC-0001 accepted | **PENDING (human)** | `docs/rfcs/0001-contract-v2.md` says "accepted for Sprint 1", but no sign-off record exists yet. |
| Schema v2 generated | PASS | `schema/v2/audit-report.schema.json`, `schema_version` 2.0.0; export produces no diff; compat check passes. |
| Contract/golden/CI gates green | PASS | Local: contract 10, audit 196, root 17 tests; ruff/format/mypy/lint-imports clean. Remote: all open PRs report 0 failing checks. |
| Ledger fixtures 30/30 | **PENDING (human)** | 56 fixtures exist; the suite asserts `>= 30`; 9 files have explicit expected-extraction assertions. The exact 30-case matrix is proposed in PR #62 and needs the Expected column confirmed. |
| Stable rule IDs | PASS | 39 active rules, unique IDs; `scripts/check_rules.py` exits 0; registry lookup + fixture metadata. |
| 6 pilot cases | PASS | `benchmark/public/manifest.json`: 6 `pilot: true`; `benchmark/run.py` reports pilot 6/6. |
| License status explicit | PASS | `LICENSE`, `LICENSE-docs`, `docs/process/LICENSE-INVENTORY.md`; `check_licenses --require-deps` and `check_privacy --public` pass. |

## Coverage and performance (measured 2026-11-05)

- Contracts coverage: 97% (gate 90%).
- Audit coverage: 91% (gate 85%).
- Perf gate: audit 50,044 chars in 0.34 s (budget 5 s).

## Open decisions before closing

1. Add the Sprint 1 exit sign-off record (who approved, date) — a maintainer
   action; this page is not it.
2. Confirm the 30-case ledger matrix Expected column (PR #62); then the
   `>= 30` assertion can become a table-driven test.
3. Merge the remaining documentation PRs that describe shipped behavior
   (`#61`/`#62` once review is clean); `#60` is already merged at `95e7858`.
4. Decide the remaining rule-fixture review items on PR #58 (trigger coverage,
   registry versions, outline negative, `致` genre tie) — author/product call.

## Boundaries

- No precision/recall or "state of the art" claim is made here.
- Ledger-lite extracts facts and flags candidates; it does not verify truth.
- Sprint 2 (v0.2.0-beta walking skeleton) must not start until this gate is
  signed off.
