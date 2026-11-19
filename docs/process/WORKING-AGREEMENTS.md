# Working agreements

> **v8 supersession:** the unified approval, review-evidence, required-check and merge rules are in [UNIFIED-AGENT-WORKFLOW.md](UNIFIED-AGENT-WORKFLOW.md). Where this file conflicts, that file wins.

- Status: active
- Owner: @ralf003
- Scope: all human and agent contributors
- Precedence: `GOVERNANCE.md` > this file > `MERGE-GUARDIAN.md` > `REVIEW.md`/`CI.md`/`PR-ISSUE-SOP.md` > `WORKING-DISCIPLINE.md`

## 1. Non-negotiables

- `main` changes only through a pull request. No direct pushes, force-pushes, or branch deletion.
- Every PR needs an independent review record. Authors do not approve their own work.
- CI must be green before merge. Required checks cannot be skipped or bypassed.
- Private documents, customer data, internal paths, and secrets never enter the repository.
- A rule without a fixture, a false-positive note, and either a benchmark delta or an explicit no-public-case-change baseline is not mergeable.
- L3 proposals are never applied automatically. R2 changes need an independent review with A6/A7 evidence and owner policy sign-off.

## 2. Branch and commit

- Branch from the latest `main`: `<type>/<issue>-<slug>` (e.g. `contract/4-span-block-id`).
- Branch lifetime <= 5 working days; rebase on `main` at least every other day.
- Rebase-only changes with an unchanged diff do not require full re-review: record
  the new head SHA and a diff hash. Substantive changes after review require a new
  review.
- Use Conventional Commits with DCO sign-off (`git commit -s`):
  `^(feat|fix|rule|contract|docs|test|ci|chore|refactor|perf|revert|build|style)(\([a-z0-9-]+\))?!?: .{1,72}$`
- Separate generated files (`schema/`) from handwritten logic.
- Never put customer names, internal paths, tokens, or private document titles in commits, branches, or fixtures.

## 3. PR size and draft

- One issue, one concern, one PR. No drive-by refactors or dependency upgrades.
- Target <= 400 changed lines (excluding generated schema, fixtures, `uv.lock`).
  400鈥?00 lines require `size:justified` and a split rationale; >800 lines fail CI.
- **Bootstrap exception:** the initial process-adoption PR (#13) may exceed 800
  lines because it establishes the process itself. This is a one-time exception
  recorded in the merge commit; it expires immediately and cannot be cited by later
  PRs.
- Use a Draft PR until it is reviewable. Ready means: PR template complete, local
  `make check-ci` passes, issue linked, CI triggered.
- `[WIP]` is not a substitute for Draft. A ready PR with `[WIP]` may be rejected.
- Draft PRs idle for 21 days are closed; the issue stays.

## 4. Review and approval

- Review SLA: P0 security/data leak 4 working hours; rule/schema/engine 1
  working day; docs/CI/misc 2 working days.
- Review verdicts: `APPROVE`, `REQUEST_CHANGES`, `COMMENT`. `APPROVE` must include
  the checklist and an explicit "not reviewed" scope.
- Blocking comments must be resolved before merge; authors cannot resolve their own
  blocking comments.
- **No per-PR human approval is required.** Every merge needs an independent
  `review-record: v1` bound to the exact head, with `APPROVE`, `blocking: 0`,
  A6 PASS, A7 PASS, and Kilo `CRITICAL=0`/`WARNING=0`.
- Risk tiers:
  - R0 docs/tests: independent review with A6+A7 evidence.
  - R1 code: independent review with A6+A7 evidence.
  - R2 contracts/schema/`.github/`/process/release/license/security/L3/breaking:
    independent review with A6+A7 evidence + owner policy sign-off and rollback note.
- The owner retains `hold`/veto, policy sign-off, and incident authority. That is
  not a routine per-PR approval gate.
- Human legal/company approval remains required where law or a release contract
  demands it; record it in the release checklist, not as a blanket PR approval.
- Sign-off records live in `docs/process/signoffs/YYYY-MM-DD-<slug>.md`.
- `MERGE-GUARDIAN.md` implements this section; read it together with this section.

### 4.1 Agent review gate

The solo-maintainer bootstrap is retired: the repository has two maintainers
(`@ralf003`, `@jokemanfire`) and an active `main-protection` ruleset.

- Regular PRs: independent agent review record + exact-head CI.
- The QM may merge without a human approval when the review record and all gates
  pass.
- Author and reviewer sessions must differ. Same-login agent work must record
  `reviewer_kind: agent` and distinct session IDs; it is never a human approval.
- R2 changes need the owner policy sign-off in `docs/process/signoffs/`; do not
  invent a per-PR human approval rule.
- Governance changes to this file, `GOVERNANCE.md`, `CODEOWNERS`, or required
  checks still need an owner instruction and sign-off record; the 7-day comment
  period may be waived explicitly by the owner and the waiver recorded in that
  signoff, but the reviewer record still binds the final head.

## 5. Agent collaboration

| Role | Owns | Must not |
|---|---|---|
| Architect | scope, priorities, acceptance, ADR/RFC, decision memos | implement the same change and review it |
| Contracts | Pydantic models, generated schema, contract tests, migration | change audit behavior; hand-edit schema |
| Rules | registry entries, rules, fixtures, span assertions, FP negatives, benchmark delta | change schema; use pattern text as rule ID |
| CI | workflows, required checks, flake isolation, build artifacts | weaken gates; hide failures with `continue-on-error` |
| Reviewer | independent verdict, checklist, blocking/non-blocking comments | review own PR; approve without evidence |
| Security | threat model, privacy, license, dependency audit, veto | approve license exceptions |
| Docs | README/docs/changelog/examples/migration | claim unsupported capabilities; leak private data |
| Release | version, tag, release notes, rollback | skip gates; delete published tags |

### Handoff contract

Every handoff uses a YAML block with base SHA and artifact sha256. The payload is a
typed contract from `doc-harness-contracts`, not free-form chat.

```yaml
handoff: v1
task: "#4"
from: contracts
to: reviewer
base_sha: "<sha>"
branch: "contract/4-span-block-id"
scope: ["packages/doc-harness-contracts/**"]
inputs:
  - path: "docs/rfcs/0001-contract-v2.md"
    sha256: "<sha256>"
outputs:
  - path: "packages/doc-harness-contracts/src/doc_harness/contracts/common.py"
    sha256: "<sha256>"
acceptance:
  - cmd: "uv run pytest packages/doc-harness-contracts/tests -q"
    expect: "exit 0"
risks: ["span migration may break v1 readers"]
stop_if: ["schema change needs a new RFC", "new dependency required"]
```

### Parallel vs serial

**Parallel:** docs and non-doc code; distinct rule IDs with disjoint files; CI
workflow changes and business code; fixture writing and engine refactors when the
contract is frozen.

**Serial:** contracts -> generated schema -> rules/engine -> CLI/docs; RFC -> schema
-> migration -> release; required-check change -> branch protection -> merge; L3
behavior -> owner policy sign-off -> release; security review -> public release.

**Hot files** (one open PR at a time, use `lock:<area>`): `packages/doc-harness-contracts/**`,
`schema/**`, `.github/workflows/**`, `pyproject.toml`, `uv.lock`, `.github/CODEOWNERS`.

### Anti-collusion

- Author and reviewer must be different sessions/identities.
- Reviewer first writes findings independently; only then reads the PR summary.
- "Another agent said OK" is not evidence. Cite a command output or file line.
- At least change session for review; prefer a different model family.
- No reciprocal approvals (A approves B, B approves A).
- Each PR: at most 2 review rounds per agent and 3 handoffs; then escalate to a human.

## 6. Cadence

- **Sprint:** 2 weeks. One primary goal and at most two secondary goals; explicit
  "not doing" list.
- **Weekly async update:** Monday, on the sprint issue: done, one verifiable outcome
  this week, blockers, CI/review status. No daily standup.
- **Mid-sprint risk review:** 15 minutes; only blocked items and gates.
- **Sprint end:** 45-minute demo + retrospective; show reports/metrics, not slides.
- **Review window:** daily 14:00鈥?6:00 UTC (best effort); SLA measured in working days.
- **Release train:** end of sprint when gates pass; otherwise beta or delay.
- **WIP limits:** Ready 8, In Progress 3, Review 5.

## 7. Escalation

- Review SLA missed -> Architect reassigns or splits the PR.
- Technical disagreement -> two evidence rounds -> Architect decision memo -> ADR/RFC.
- Security/privacy/license -> Security veto.
- Breaking schema -> Contracts veto.
- Deadlock -> do not merge; keep the status quo.

## 8. Exceptions

Every exception needs an issue, expiry date, approver, and retrospective. Exceptions
are never allowed for: direct push to `main`, skipping CI, private data in the repo,
or applying L3 without sign-off.

## 9. Branch protection status

`main` uses the active ruleset `main-protection` (id `26587270`): PR required,
strict required checks (`CI gate`, `review-gate`), 0 approvals, linear
history, no force-push/deletion, no bypass. `Kilo Code Review` is advisory.
The repository currently allows **rebase merges only**; squash is disabled.
See `BRANCH-PROTECTION.md`.

- CI is enforced at the GitHub level for the configured checks.
- Merge only after green exact-head CI + a valid `review-record: v1`.
- Do not use admin bypass.
- `commit-lint` is live (aggregated under `CI gate`, #116); `review-gate` is live (#132, `369cb4a`) and is a required ruleset check.

## 10. Change log

Changes to this file are R2: an independent review with A6/A7 evidence, owner instruction,
and a sign-off record. Record date, change, and policy version.


