# Agent team

> **v8 supersession:** the unified approval, review-evidence, required-check and merge rules are in [UNIFIED-AGENT-WORKFLOW.md](UNIFIED-AGENT-WORKFLOW.md). Where this file conflicts, that file wins.

Doc-Harness uses a small, typed agent team. Agents do not replace legally required
human signatures; R0/R1 merge approval is Kilo + deterministic CI under v8, and
R2 requires a head-bound human approval.

## Roles

| Role | Owns | Must not |
|---|---|---|
| Architect | scope, priorities, acceptance, ADR/RFC, decision memos | implement and review the same change |
| Contracts | Pydantic models, generated schema, contract tests, migration | change audit behavior; hand-edit schema |
| Rules | registry, rules, fixtures, span assertions, FP negatives, benchmark delta | change schema; use pattern text as rule ID |
| CI | workflows, required checks, flake isolation, build artifacts | weaken gates; hide failures |
| Reviewer | independent verdict, checklist, blocking comments | review own PR; approve without evidence |
| Security | threat model, privacy, license, dependency audit, veto | approve license exceptions |
| Docs | README/docs/changelog/examples/migration | claim unsupported capabilities |
| Release | version, tag, release notes, rollback | skip gates; delete published tags |
| Quality Manager (QM) | runs the guardian, posts review-gate evidence, merges R0/R1 | author the same PR; merge R2 without head-bound approval |

Author and reviewer must be different sessions/identities. No reciprocal approvals.
Under v8, R0/R1 merge on Kilo + `CI gate` + `review-gate`; R2 needs a head-bound
human approval and R2a needs A7; hard-protected paths are human-merged. Agent
review is never a human signature where law or a release contract requires one.

## Handoff contract

Every handoff is a YAML index plus typed artifacts with hashes:

```yaml
handoff: v1
task: "#6"
from: contracts
to: rules
base_sha: "<sha>"
branch: "contract/6-ledger-lite"
scope: ["packages/doc-harness-contracts/**", "packages/doc-harness-audit/src/doc_harness/audit/ledger/**"]
inputs:
  - path: "docs/rfcs/0002-ledger-lite.md"
    sha256: "<sha256>"
outputs:
  - path: "packages/doc-harness-contracts/src/doc_harness/contracts/ledger.py"
    sha256: "<sha256>"
acceptance:
  - cmd: "uv run pytest packages/doc-harness-contracts/tests -q"
    expect: "exit 0"
risks: ["fact extraction may miss CJK units"]
stop_if: ["schema needs a new RFC", "new dependency required"]
```

Rules:

- One artifact has one owner.
- Never write the same path in parallel.
- Handoffs carry a base SHA so reviewers do not work against stale code.
- `stop_if` triggers a stop and an Architect decision; agents do not expand scope.

## Current sprint assignments

Sprint 1 issues: [#4](https://github.com/Agentic-Harness-Stack/doc-harness/issues/4) 鈥?[#12](https://github.com/Agentic-Harness-Stack/doc-harness/issues/12).

| Issue | Primary | Agent reviewer | Notes |
|---|---|---|---|
| #4 contract v0.2 | Contracts | Reviewer | RFC first; external evidence for breaking schema |
| #5 block-aware span | Contracts | Reviewer | docx tables/comments/revisions |
| #6 ledger-lite | Contracts + Rules | Reviewer | no LLM/network |
| #7 ledger rules | Rules | Reviewer | 5 positive + 5 negative per family |
| #8 rule registry | Rules + Contracts | Reviewer | stable IDs, migration map |
| #9 CI hardening | CI | Reviewer | required checks; branch protection fallback |
| #10 benchmark design | Architect | Reviewer (different session) | 30 cases + 6 pilots |
| #11 public/private + license | Security | Reviewer | release blocker; legal handled in release checklist |
| #12 docs | Docs | Reviewer | contract/ledger/rule/data policy |


## Parallel and serial work

**Parallel:** docs; distinct rule IDs with disjoint files; CI changes; fixture
writing; benchmark annotation; read-only research.

**Serial:** contracts -> schema -> rules/engine -> CLI/docs; RFC -> schema ->
migration -> release; required checks -> branch protection -> merge; L3 behavior ->
owner policy sign-off -> release; security review -> public release.

**Hot files:** one open PR at a time (`lock:contracts`, `lock:ci`):
`packages/doc-harness-contracts/**`, `schema/**`, `.github/workflows/**`,
`pyproject.toml`, `uv.lock`, `.github/CODEOWNERS`.

## Review independence

- Reviewer receives issue, diff, CI artifacts, and acceptance commands only.
- Reviewer writes findings before reading the author's summary.
- An APPROVE cites commands/file lines; "another agent said OK" is invalid.
- At least change session; prefer a different model family.
- Each PR: max 2 review rounds per agent, 3 handoffs; then escalate to a human.

## Escalation

- Blocked > 1 day -> Architect.
- Technical disagreement -> two evidence rounds -> decision memo -> ADR/RFC.
- Security/privacy/license -> Security veto.
- Breaking schema -> Contracts veto.
- L3 application -> owner policy sign-off only; no per-PR human approval.


