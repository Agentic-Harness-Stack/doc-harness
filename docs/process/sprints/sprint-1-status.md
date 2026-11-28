> Status snapshot, **not a sign-off**. This page records the Sprint 1 exit-gate
> evidence and open human decisions so a maintainer can close the sprint. It
> does not accept the gate.

# Sprint 1 status: contracts v0.2 + ledger-lite + CI

Date: 2026-11-07
Baseline: `origin/main` @ `03a95b9` (includes #72/#74, #77 diff pairs,
#78/#80-#84 benchmark docs, #75 QM policy, and #31 sign-off trust).

## Exit gate

PLAN defines the gate as: RFC-0001 accepted; schema v2 generated;
contract/golden/CI gates green; ledger fixtures 30/30; stable rule IDs; 6 pilot
cases; license status explicit.

| Gate | Status | Evidence |
|---|---|---|
| RFC-0001 accepted | **PENDING (human)** | `docs/rfcs/0001-contract-v2.md` says "accepted for Sprint 1", but no sign-off record exists yet. |
| Schema v2 generated | PASS | `schema/v2/audit-report.schema.json`, `schema_version` 2.0.0; export produces no diff; compat check passes. |
| Contract/golden/CI gates green | PASS | Local: contract 10, audit 201, root 27 tests; ruff/format/mypy/lint-imports clean. Remote: main CI gate green at the baseline. |
| Ledger fixtures 30/30 | **RECORDED (agent); human acceptance pending** | 56 fixtures exist; the suite asserts `>= 30`; 9 files have explicit expected-extraction assertions. The 30-case matrix is merged in `docs/reference/ledger-30-case-matrix.md` (#68, supersedes #62); its Expected column is agent-recorded in #115; human acceptance is pending and is recorded by a maintainer sign-off under `docs/process/signoffs/` (for example `<date>-ledger-30-case.md`). |
| Stable rule IDs | PASS | 43 active rules, unique IDs; `scripts/check_rules.py` exits 0; registry lookup + fixture metadata. |
| 6 pilot cases | PASS | `benchmark/public/manifest.json`: 6 `pilot: true`; `benchmark/run.py` reports pilot 6/6. |
| License status explicit | PASS | `LICENSE`, `LICENSE-docs`, `docs/process/LICENSE-INVENTORY.md`; `check_licenses --require-deps` and `check_privacy --public` pass. |

## Coverage and performance (measured 2026-11-06)

- Contracts coverage: 97% (gate 90%).
- Audit coverage: 92% (gate 85%).
- Perf gate: audit 50,044 chars in 0.41 s (budget 5 s).

## Open decisions before closing

1. Add the Sprint 1 exit sign-off record (who approved, date) — a maintainer
   action; this page is not it. The ready-to-fill packet is
   [sprint-1-signoff-packet.md](sprint-1-signoff-packet.md).
2. The 30-case Expected column is agent-recorded in #115; human acceptance is
   pending. The `>= 30` assertion can become a table-driven test.
3. Documentation PRs that describe shipped behavior are merged
   (#60/#63/#65/#66/#67/#68, #72, #77/#78, #80-#84); no action.
4. Rule-fixture review items: #69 added trigger coverage and bumped the seven
   rule versions to 1.1.0; #74 made the outline negative a finished proposal.
   No remaining action.
5. QM policy (#75) is merged and the nightly -> QM auto-merge loop is
   operational. The release checklist and draft release notes are pending in
   #79 for human sign-off.

## Boundaries

- No precision/recall or "state of the art" claim is made here.
- Ledger-lite extracts facts and flags candidates; it does not verify truth.
- Sprint 2 (v0.2.0-beta walking skeleton) must not start until this gate is
  signed off.
