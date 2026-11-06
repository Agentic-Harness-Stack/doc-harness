# Working Agreements

- Status: active
- Owner: @ralf003
- Scope: all human and agent contributors
- Precedence: `GOVERNANCE.md` > this file > other habits

## 1. Non-negotiables

- `main` changes only through a pull request. No direct pushes, force-pushes, or branch deletion.
- Every PR needs an independent review record. Authors do not approve their own work.
- CI must be green before merge. Required checks cannot be skipped or bypassed.
- Private documents, customer data, internal paths, and secrets never enter the repository.
- A rule without a fixture, a false-positive note, and either a benchmark delta or an explicit no-public-case-change baseline is not mergeable.
- L3 proposals are never applied automatically. High-risk changes need human sign-off.

## 2. Branch and commit

- Branch from the latest `main`: `<type>/<issue>-<slug>` (e.g. `contract/4-span-block-id`).
- Branch lifetime <= 5 working days; rebase on `main` at least every other day.
- Rebase-only changes with an unchanged diff do not require full re-review: record
  the new head SHA and a diff hash. Substantive changes after review require a new
  review.
- Use Conventional Commits with DCO sign-off (`git commit -s`):
  `^(feat|fix|rule|contract|docs|test|ci|chore|refactor|perf|revert)(\([a-z0-9-]+\))?!?: .{1,72}$`
- Separate generated files (`schema/`) from handwritten logic.
- Never put customer names, internal paths, tokens, or private document titles in commits, branches, or fixtures.

## 3. PR size and draft

- One issue, one concern, one PR. No drive-by refactors or dependency upgrades.
- Target <= 400 changed lines (excluding generated schema, fixtures, `uv.lock`).
  400–800 lines require `size:justified` and a split rationale; >800 lines fail CI.
- **Bootstrap exception:** the initial process-adoption PR (#13) may exceed 800
  lines because it establishes the process itself. This is a one-time exception
  recorded in the merge commit; it expires immediately and cannot be cited by later
  PRs.
- Use a Draft PR until it is reviewable. Ready means: PR template complete, local
  `make check-ci` passes, issue linked, CI triggered.
- `[WIP]` is not a substitute for Draft. A ready PR with `[WIP]` may be rejected.
- Draft PRs idle for 21 days are closed; the issue stays.

## 4. Review and sign-off

- Review SLA: P0 security/data leak 4 working hours (solo mode: next review window,
  documented); rule/schema/engine 1 working day; docs/CI/misc 2 working days.
- Review verdicts: `APPROVE`, `REQUEST_CHANGES`, `COMMENT`. `APPROVE` must include
  the checklist and a "not reviewed" scope.
- Blocking comments must be resolved before merge; authors cannot resolve their own
  blocking comments.
- Two human approvals required for high-risk product changes: breaking schema,
  L3/verdict semantics, P0 rule changes, parser/MCP/network/LLM/credentials,
  release/license, benchmark methodology, vendored code. Governance changes use
  §4.1 while the project has one maintainer.
- Human sign-off required (cannot be delegated to an agent) for: applying L3 to a
  real document, schema major changes, public release, license/provenance
  conclusions, external benchmark/SOTA claims, security disclosure, governance changes.
- Sign-off records live in `docs/process/signoffs/YYYY-MM-DD-<slug>.md`.

### 4.1 Solo-maintainer bootstrap

GitHub does not allow self-approval. Until a second human maintainer has write access:

- **Regular PRs:** one independent review record + green CI. The reviewer must use a
  different session/identity and receives only the issue, diff, CI artifacts, and
  acceptance commands. This is **not** human sign-off.
- **High-risk product PRs** (schema breaking, L3, security, release, license):
  two human approvers outside the author, including at least one external expert;
  the sign-off must be **S1 or stronger** (signed commit/OIDC/enterprise trail).
  S0 local records are intent only. If unavailable, the PR stays open.
- **Governance changes** (this file, `GOVERNANCE.md`, `CODEOWNERS`, required checks):
  one human maintainer + one independent review record + a 7-day public comment
  period, recorded in `docs/process/signoffs/`. The record must state that the
  two-human rule is deferred under this clause.
- **Initial adoption:** PR #13 is the bootstrap decision itself. Record the signed
  head SHA in `docs/process/signoffs/2026-11-02-bootstrap-governance.md`.
  The 7-day comment period applies to subsequent governance changes, not to this
  initial adoption.
- **Administrative signoff commit:** a commit that only adds or updates a signoff
  record does not invalidate the signoff for its parent head. The record must state
  `signed_head_sha` and that the admin commit contains no substantive changes.
- This bootstrap expires automatically when a second human maintainer is added; add
  the date and the new approval rule to `GOVERNANCE.md` in the same PR.
- An agent review is never a human approval and never satisfies a sign-off.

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
behavior -> human sign-off -> release; security review -> public release.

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
- **Review window:** daily 14:00–16:00 UTC (best effort); SLA measured in working days.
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

GitHub branch protection/rulesets are unavailable on the current private free-plan
repository (API 403). Until the repository moves to GitHub Pro/Team or becomes
public:

- CI is advisory at the GitHub level; merge discipline is enforced by this document.
- Merge only after green CI + independent review record + resolved blocking comments.
- Do not use admin bypass.
- When protection becomes available, apply the settings in
  `docs/process/BRANCH-PROTECTION.md` before the next release.

## 10. Change log

Changes to this file require a PR and two human reviews; while the project has one
maintainer, §4.1 applies (one maintainer + independent review record + 7-day comment
period). Record date, change, and approvers.
