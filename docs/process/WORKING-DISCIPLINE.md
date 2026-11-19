# Working discipline

> **v8 supersession:** the unified approval, review-evidence, required-check and merge rules are in [UNIFIED-AGENT-WORKFLOW.md](UNIFIED-AGENT-WORKFLOW.md). Where this file conflicts, that file wins.

Every task uses this loop. If a step does not apply, say why in the PR or
handoff; do not skip it silently.

## 0. Precedence, ownership, git, review, done

These six clarifications apply to every task. They do not replace the governing
documents; they remove ambiguity in how this loop applies them.

**Precedence.** Precedence is
[GOVERNANCE.md](../../GOVERNANCE.md) > [WORKING-AGREEMENTS.md](WORKING-AGREEMENTS.md)
> [MERGE-GUARDIAN.md](MERGE-GUARDIAN.md) > the process gate documents
([REVIEW.md](REVIEW.md), [CI.md](CI.md), [PR-ISSUE-SOP.md](PR-ISSUE-SOP.md)) >
this document. `PR-ISSUE-SOP.md` is
authoritative for how the automated PR/issue gate applies the gate documents. If
this document conflicts with a higher document, the higher document wins and
this document is the bug.

**Ownership.** Claim the issue and the branch before editing: assign/comment on
the issue and push the branch so it is visible. One writer per file. A handoff
lists the exact paths being transferred, not an area or a glob.

**Git.** Never force-push `main`. `--force-with-lease` is allowed only on your own
feature branch that no one else has based work on. Do not delete branches
manually; rely on GitHub auto-deletion or a maintainer. Never delete `main` or
another owner's branch.

**Review.** One PR, one concern. A PR over 400 changed lines must be split or
carry `size:justified` and a split rationale (the gate still fails over 800).
Each agent gets at most two review rounds on a PR; after the second unresolved
round, escalate to a human. The reviewer does not edit the PR; findings go in
the review record.

**Done.** A task is done only when all of these are true: acceptance evidence is
recorded, main CI is green on the merge SHA, docs/decision log/PLAN/README are
consistent with the change, and a durable asset is deposited (section 6).
"Merged" is not "done"; a merged PR with missing evidence stays open as an issue.

**Decision propagation.** Any change to default behavior updates, in the same PR:
the decision log (`docs/architecture/system-design-decisions.md`), the system
design, `docs/process/PLAN.md`, the README(s), `docs/architecture/feature-matrix.md`,
and the acceptance tests. A command default change that skips one of these is
incomplete.

## 1. Read before work

Read the current versions, not memory:

- [GOVERNANCE.md](../../GOVERNANCE.md),
  [WORKING-AGREEMENTS.md](WORKING-AGREEMENTS.md)
- `docs/process/REVIEW.md`, `docs/process/CI.md`, `docs/process/PR-ISSUE-SOP.md`
- `docs/process/PLAN.md` and the active issue/PR
- `docs/architecture/system-design.md` and `system-design-decisions.md`
- `docs/architecture/feature-matrix.md`
- the files you are about to change, plus their tests and fixtures

If the task changes an invariant, interface, data model, deployment, or security
boundary, read the relevant ADR first and add/update one.

## 2. Start

1. Restate the task as a concrete, testable acceptance result.
2. Link an issue; if none exists, create one with type, priority, size, sprint,
   and acceptance criteria.
3. Classify risk: high-risk means breaking schema, L3/verdict semantics, P0
   rules, parser/MCP/network/LLM/credentials, release/license, benchmark
   methodology, vendored code, security, or governance.
4. Claim the issue and create a short-lived branch from the latest
   `origin/main`; announce the branch before the first edit.
5. Write the smallest change that satisfies the acceptance result.
6. Prefer reuse: Docling/MarkItDown, Vale/textlint, MiniCheck/AlignScore,
   redlines, and the standard library. Do not rebuild a parser, grammar linter,
   diff engine, or general factuality model.

## 3. While working

- One writer per file; do not edit another owner's files without a handoff.
- Contract/schema first, then implementation, then tests.
- Deterministic first; LLM use is opt-in, versioned, and never the sole source of
  a P0.
- No silent source writes. Command-level defaults are defined in D12:
  `review`/CI `check` audit only; `rewrite` returns a proposal/redline; `fix`
  returns a complete revised copy plus diff, change summary, and fact-drift
  report without touching the original; `diff` is read-only. Only explicit
  `fix --in-place` writes the source, after confirmation, backup, and the
  required L2/L3 sign-off. `rewrite` and `fix` are separate commands, not
  competing defaults.
- No secrets, real PII, production credentials, or private documents in git,
  CI, logs, fixtures, or artifacts.
- Keep findings evidence-based: span, quote, rule ID, severity, confidence.
- Add a negative test for every authorization, replay, stale generation,
  timeout, disconnect, duplicate delivery, or missing-evidence path.
- Keep the diff small; do not mix unrelated refactors with behavior changes.
- Update the docs that the change makes false, not just the ones you like.

## 4. Before the PR

- Run the local gate suite in `PR-ISSUE-SOP.md` section 3.
- Confirm the exact-head CI is green; do not rely on an older run.
- Check size with `scripts/check_pr_size.py`; use `size:justified` or
  `size:bootstrap` only with a rationale.
- Commit with DCO sign-off; use a conventional title and a linked issue.
- Request an independent review; never self-approve. A6 + A7 evidence is required;
  use a different session/identity. R2 changes also need the owner policy sign-off;
  there is no per-PR human approval.
- One PR, one concern. A PR over 400 changed lines is split or carries
  `size:justified` with a rationale; the hard gate is 800.
- Each agent gets at most two review rounds on a PR; after the second unresolved
  round, escalate to a human. The reviewer does not edit the PR.
- State what was not reviewed, what could break, and how to roll back.

## 5. Merge and after

- Merge only when the SOP says `status:ready-to-merge`.
- Use the configured merge method (currently rebase); include review evidence and `Signed-off-by`.
- Verify the main CI on the merge SHA.
- Close the issue only with `acceptance-evidence` (command/check + result), or a
  concrete duplicate/superseded reference.
- Remove temporary labels and run artifacts. Branch cleanup follows
  `WORKING-AGREEMENTS.md`; do not delete branches manually.
- Done means: acceptance evidence, green main CI on the merge SHA, consistent
  docs/decision log/PLAN/README, and a durable asset. Merge alone is not done.

## 6. Deposit what the next person needs

Every task should leave at least one durable asset:

- decision log entry or ADR for a design choice;
- fixture, golden report, mutation case, or benchmark case for a behavior;
- negative test for a failure mode;
- waiver with owner, reason, scope, expiry, and rule version;
- review record or sign-off with the exact head;
- runbook/checklist for an operational step;
- changelog line for a user-visible change;
- a short note on what was learned, what remains, and what would change the
  decision.

If nothing was deposited, the task probably only moved code and will be redone.

## 7. Handoff

Report:

- files changed and why;
- commands run and exact results;
- contracts/schemas/docs updated;
- risks, known gaps, and rollback;
- next action and owner;
- anything the next person must not assume.

## 8. Never

- Force-push `main`, admin-merge, or bypass a failed gate. On your own unshared
  feature branch, `--force-with-lease` is allowed; never on a shared branch.
- Rewrite a source document by default; silently change facts, numbers, dates,
  units, negations, commitments, or risks.
- Claim SOTA, "industry first", or a benchmark result not measured on this head.
- Add unlicensed vendored code, secrets, private paths, or private documents.
- Let an agent review stand in for the owner policy sign-off where policy requires it.
- Close an issue because a PR merged; close it because acceptance is evidenced.

## 9. Copy-paste task checklist

```text
[ ] issue + acceptance + owner + sprint
[ ] risk classified (R0 / R1 / R2)
[ ] branch from latest origin/main
[ ] read governing docs + changed files
[ ] small diff; contracts first
[ ] local gates pass
[ ] negative test added
[ ] docs/decision log updated
[ ] exact-head CI green
[ ] independent review record (APPROVE, blocking 0)
[ ] configured merge + DCO
[ ] main CI green
[ ] issue acceptance evidence
[ ] durable asset deposited (fixture/decision/test/runbook)
[ ] handoff: files, evidence, risks, rollback, next
```


