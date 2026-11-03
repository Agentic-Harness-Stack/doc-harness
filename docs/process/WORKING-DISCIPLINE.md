# Working discipline

Every task uses this loop. If a step does not apply, say why in the PR or
handoff; do not skip it silently. This document is subordinate to
[GOVERNANCE.md](../../GOVERNANCE.md) and
[WORKING-AGREEMENTS.md](WORKING-AGREEMENTS.md).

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
4. Create a short-lived branch from the latest `origin/main`.
5. Write the smallest change that satisfies the acceptance result.
6. Prefer reuse: Docling/MarkItDown, Vale/textlint, MiniCheck/AlignScore,
   redlines, and the standard library. Do not rebuild a parser, grammar linter,
   diff engine, or general factuality model.

## 3. While working

- One writer per file; do not edit another owner's files without a handoff.
- Contract/schema first, then implementation, then tests.
- Deterministic first; LLM use is opt-in, versioned, and never the sole source of
  a P0.
- No silent source writes. Rewrite is proposal-first; apply is explicit.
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
- Request an independent review; never self-approve. Use `qa-verifier` for
  code/contract/security changes and a different session/identity for docs. This
  is an agent review, not the human high-risk sign-off in section 8.
- State what was not reviewed, what could break, and how to roll back.

## 5. Merge and after

- Merge only when the SOP says `status:ready-to-merge`.
- Squash merge; include the review evidence and `Signed-off-by`.
- Verify the main CI on the merge SHA.
- Close the issue only with `acceptance-evidence` (command/check + result), or a
  concrete duplicate/superseded reference.
- Remove temporary labels, branches, and run artifacts.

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

- Force-push `main`, admin-merge, or bypass a failed gate.
- Rewrite a source document by default; silently change facts, numbers, dates,
  units, negations, commitments, or risks.
- Claim SOTA, "industry first", or a benchmark result not measured on this head.
- Add unlicensed vendored code, secrets, private paths, or private documents.
- Let an agent review stand in for a human high-risk sign-off.
- Close an issue because a PR merged; close it because acceptance is evidenced.

## 9. Copy-paste task checklist

```text
[ ] issue + acceptance + owner + sprint
[ ] risk classified (low / high)
[ ] branch from latest origin/main
[ ] read governing docs + changed files
[ ] small diff; contracts first
[ ] local gates pass
[ ] negative test added
[ ] docs/decision log updated
[ ] exact-head CI green
[ ] independent review record (APPROVE, blocking 0)
[ ] squash merge + DCO
[ ] main CI green
[ ] issue acceptance evidence
[ ] durable asset deposited (fixture/decision/test/runbook)
[ ] handoff: files, evidence, risks, rollback, next
```
