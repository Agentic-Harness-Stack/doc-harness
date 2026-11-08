> **Request for sign-off — this is not a sign-off.** When approved, copy the
> fields at the bottom into `docs/process/signoffs/YYYY-MM-DD-rfc-0001.md`.

# RFC-0001 sign-off packet (Sprint 1)

Date: 2026-11-05
Base: `origin/main` @ `b95b0bc`

## Decision requested

Accept [RFC-0001 Contract v2](../../rfcs/0001-contract-v2.md) as the Sprint 1
contract baseline:

- `schema_version` is `2.0.0`; `schema/v2/` is generated, not hand-edited.
- The three invariants plus the compatibility rule hold (P0 needs span/evidence; a dimension with
  `not_audited` cannot pass; v1 reports upcast with documented limitations;
  breaking changes after v2 need a new RFC and major version).

## What the signer attests

1. The v2 schema and the three invariants plus the compatibility rule are the intended contract for Sprint 1.
2. The v1 upcast limitations are acceptable and accurately documented.
3. No unresolved P0 contract/schema issue remains in the reviewed scope.
4. Future breaking changes require a new RFC, not an in-place edit of v2.

## Evidence

- RFC: `docs/rfcs/0001-contract-v2.md` (Decision, Compatibility, Tests).
- Schema: `schema/v2/audit-report.schema.json`; `scripts/export_schema.py`
  produces no diff; `check_schema_compat.py --base origin/main` passes.
- Tests: root 17, contracts 10, audit 201; contracts coverage 97%, audit 91%;
  ruff/format/mypy/lint-imports clean.
- Migration: `docs/reference/contracts.md` documents the v1 -> v2 upcast and its
  limitations.
- CI: the main CI gate is green at this baseline.

## Not covered by this sign-off

- Ledger 30-case expectations are agent-recorded in #115 under policy v7;
  humans may override; they are separate from this RFC sign-off.
- Merge automation / governance (separate decision and sign-off).
- Sprint 2 scope or any new v0.2.0-beta deliverable.
- Truth, freshness, or precision/recall claims about the audit output.

## Suggested sign-off fields

Use `docs/process/signoffs/TEMPLATE.md`:

- Decision / change: Accept RFC-0001 Contract v2 for Sprint 1.
- Base SHA: `b95b0bc` (or current `origin/main` at signing).
- Head SHA: the RFC/schema commit being signed.
- Signer / role: maintainer.
- Decision: approve.
- Scope: contract/schema only; excludes ledger 30-case, merge automation,
  Sprint 2, and accuracy claims.
- Expiry: invalid if the RFC, `schema/v2/`, or the three invariants or compatibility rule change;
  re-sign after such a change; any new commit after the Head SHA invalidates the sign-off.

## After signing

1. Add `docs/process/signoffs/YYYY-MM-DD-rfc-0001.md`.
2. Update `docs/process/sprints/sprint-1-status.md` (RFC row -> PASS).
3. Close Sprint 1 when the ledger 30-case item is human-accepted (maintainer sign-off under `docs/process/signoffs/`) and the RFC sign-off is complete.
