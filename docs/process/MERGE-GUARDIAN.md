# Merge Guardian (policy v1)

Status: active by Owner instruction, 2026-11-05. This automates the regular-PR
merge gate in `WORKING-AGREEMENTS.md` §4.1 (independent review + green CI); it is
**not** a substitute for the human sign-off required for high-risk changes.

## Scope

- Repository: `Agentic-Harness-Stack/doc-harness`, base `main`.
- Regular PRs only. High-risk and governance PRs stay manual.
- The guardian never writes code, never pushes `main`, and never force-pushes.

## Eligibility (all required)

1. PR is open, not draft, base `main`, head from this repository (not a fork).
2. No `hold` label; `DOC_HARNESS_MERGE_PAUSE=1` is not set.
3. Changed files do not include `GOVERNANCE.md`, `LICENSE*`, `docs/process/**`,
   `docs/adr/**`, or `.github/**`.
4. `additions + deletions <= 400`.
5. Latest check per name: `CI gate`, `dco`, `privacy`, `license`, `pr-title`,
   `pr-size`, and every `test (...)` matrix job are `success` (skipped/neutral
   count as success). No failing, pending, or cancelled check.
6. The latest Kilo review on the PR is **Status: No Issues Found** and refers to
   the current head SHA (or the review is newer than the head commit).
7. GitHub reports `mergeable: true`.

## Merge

- Squash only, pinned to the head SHA:
  `PUT /pulls/{n}/merge {"merge_method":"squash","sha":"<head>"}`.
- After merge, post one audit comment: policy v1, head SHA, `CI gate` result,
  review status, squash.
- Maximum 3 merges per run. Any 403/405/409 is reported, not retried.

## Audit, pause, rollback

- Audit log: `%TEMP%\kilo\dh-merge\<UTC date>.md` plus the PR comment.
- Pause one PR: add `hold`. Pause all: set `DOC_HARNESS_MERGE_PAUSE=1`.
- Rollback: disable the `main-protection` ruleset (id 26587270), set
  `allow_auto_merge=false`, and delete the guardian cron task wku_1a9f8c8c4001JbS4MVDSxK9H8V.

## Authority

- Owner instruction, 2026-11-05: adopt this guardian, the `main-protection`
  ruleset, and repository auto-merge to remove the manual merge bottleneck.
- The Owner may revoke or change this policy at any time; the guardian must stop
  when paused.
