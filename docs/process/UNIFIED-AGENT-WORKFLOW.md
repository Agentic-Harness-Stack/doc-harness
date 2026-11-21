# Unified agent workflow (v8)

Status: active after owner approval. Supersedes conflicting text in
`MERGE-GUARDIAN.md`, `REVIEW.md`, `CI.md`, `BRANCH-PROTECTION.md`,
`PR-ISSUE-SOP.md`, `WORKING-AGREEMENTS.md`, `WORKING-DISCIPLINE.md`, and
`AGENT-TEAM.md` for approval, review evidence, required checks, and merge.

## Decision

- kilo-code-bot is the default LLM reviewer on every PR.
- The merge gate is deterministic CI plus an exact-head `review-gate` check.
- R0/R1 auto-merge by the deterministic guardian after `CI gate` + Kilo clean.
- R2 requires a head-bound human approval; R2a also requires an adversarial review report.
- Hard-protected paths require head-bound approval; guardian bot-merges after exact-head review-gate success. Gate-critical changes also require adversarial review and post-merge canary. Truth documents may be merged by
  the protected truth-integrator with a separate identity.
- Labels and free-text comments are not merge evidence.
- QA verification is the deterministic evidence check by default; the QA verification agent runs only for
  an explicit escalation. adversarial review runs for R2a or a Kilo CRITICAL/WARNING.

## Required checks

- `CI gate` (aggregate: lint, format, types, tests, coverage, schema, DCO,
  commit-lint, privacy, license, size).
- `review-gate` (Kilo exact-head JSON verdict, risk, evidence, approvals).
- `Kilo Code Review` is advisory; `review-gate` reads its check-run.

## Risk

- R0: docs, new tests, claims.
- R1: normal code, modified tests, examples.
- R2a: invariant/runtime/policy/evidence/delivery/scheduler, services, spec,
  workflows, agent definitions, tools, scripts, contracts, schema, process.
- R2b: deploy, platform, packages, architecture/ADR/RFC, root build/config.
- R3: security incidents; human only.
- Unmatched paths are R2b (fail closed).
- Hard-protected paths require approval; R2a review requirements still
  apply.

## Kilo

Only a completed `Kilo Code Review` check-run from `kilo-code-bot` on the exact
head is accepted. Its `output.text` must contain a structured
`kilo-verdict-v1` JSON object or one unambiguous verdict marker. CRITICAL blocks;
WARNING requires a head-bound human waiver. Empty or unknown output fails closed.
Comments, labels, and human-authored markers are not Kilo verdicts.

## Merge

`scripts/guardian.py` performs a CAS rebase merge (`sha=head`) only when
`CI gate` and `review-gate` are successful on the head, no hold/needs-human
label exists, and no `main-broken` incident is open. It never executes PR code.
Post-merge verification runs in the same workflow; failure opens a `main-broken`
incident and pauses merges.

## Human boundary

Humans: approve R2, handle R3/security, and execute
documented break-glass. Everything else is deterministic.

## Evidence

`evidence_check.py` runs on trusted base code and reads the PR head with git
only. R1/R2 must pass claim/issue, tests, docs, DCO, size, secret and test-delta
checks. QA verification/adversarial review reports are head-bound comments with an allowlisted login and a
report hash; `reviewers.yml` is hard-protected and read from the default branch.

## CI

`ci.yml` runs on PR events and main only; label/comment events do not rerun the
full matrix. `review-gate` reacts to Kilo completion, waiver/escalation comments,
and a 30-minute fallback. `guardian` reacts to CI/review-gate completion and a
30-minute fallback.

## Strict branches

`main` does not require branches to be up to date. The guardian merges the exact
reviewed head into the current main; post-merge verification catches integration
failures. A merge queue is the future option if strict up-to-date is required.

## PR size

- ≤400 changed lines: normal.
- 401–800: size:justified with a rationale.
- >800: size:atomic plus independent adversarial review; split only when the change is separable.

Changed-line counting excludes .kilo/claims/**, lockfiles, generated schema,
fixtures and benchmark cases. size:bootstrap is only for process migrations.

## Bootstrap exception

A process/workflow adoption PR may exceed 800 lines only when all hold:

- the size:bootstrap label is present;
- the PR body contains Bootstrap-Exception: YYYY-MM-DD with a future date;
- the PR is owner-reviewed; hard-protected files are bot-merged after head-bound approval.

This exception never applies to feature code. Remove the label and marker after the migration.

## R2 approval comment

If the owner is also the PR author and GitHub forbids a self-approval, post a
head-bound comment instead:

`	ext
<!-- approval-v1 head=<sha> verdict=APPROVE scope=owner-self-review -->
`

The gate requires uthor_association OWNER/MEMBER/COLLABORATOR, the exact head,
and, for self-review, a report on the same head. Normal reviews use
scope=normal.
