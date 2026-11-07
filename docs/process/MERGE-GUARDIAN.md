# Quality Manager (policy v3)

Status: active by Owner instruction, 2026-11-07. Supersedes v2.
The Quality Manager (QM) is an independent role: authors open PRs, the QM runs
A6/A7 review plus the **Kilo CRITICAL/WARNING hard gate** on the exact head SHA,
and merges only when every gate passes. The human does not participate in routine
nightly merges.

## Scope

- Repository: `Agentic-Harness-Stack/doc-harness`, base `main`.
- Regular PRs: QM review + merge, no human in the loop.
- High-risk/governance PRs: QM comments “needs human sign-off” and never merges.
- The QM never writes code, never pushes `main`, and never force-pushes.

## Eligibility (all required)

1. PR is open, not draft, base `main`, head from this repository (not a fork).
2. No `hold` label; `DOC_HARNESS_MERGE_PAUSE=1` is not set.
3. Changed files do not include `GOVERNANCE.md`, `LICENSE*`, `docs/process/**`,
   `docs/adr/**`, or `.github/**`.
4. Size: `additions + deletions <= 400`; if the PR has the `size:justified`
   label, allow up to `<= 800` (the repository's pr-size hard cap).
5. Latest check per name: `CI gate`, `dco`, `privacy`, `license`, `pr-title`,
   `pr-size`, and every `test (...)` matrix job are `success` (skipped/neutral
   count as success). No failing, pending, or cancelled check.
6. Hard review gate on the same head SHA:
   - The latest `<!-- kilo-review -->` comment refers to this head (matching
     “current HEAD (`<sha>`)”, or created after the head commit). Missing/stale
     review means wait.
   - Its `Status` is `No Issues Found`, **or** `Issues Found` with
     **CRITICAL = 0 and WARNING = 0**. SUGGESTIONs may remain but are recorded.
   - **A6 `qa-verifier` PASS** (full gate run in a clean worktree) and
     **A7 `code-reviewer` PASS** (no P0/P1).
7. GitHub reports `mergeable: true`.

## Merge

- Squash only, pinned to the head SHA:
  `PUT /pulls/{n}/merge {"merge_method":"squash","sha":"<head>"}`.
- After merge, post one audit comment: policy v3, head SHA, `CI gate` result,
  Kilo CRITICAL/WARNING counts, A6 PASS, A7 PASS (with P2 list), squash.
- Maximum 1 merge per run (A6/A7 are heavy). Any 403/405/409 is reported, not
  retried. If the head moves during review, the run is abandoned.

## Audit, pause, rollback

- Audit log: `%TEMP%\kilo\dh-quality\<UTC date>.md` plus the PR comment.
- Pause one PR: add `hold`. Pause all: set `DOC_HARNESS_MERGE_PAUSE=1`.
- Rollback: disable the `main-protection` ruleset (id 26587270), set
  `allow_auto_merge=false`, and delete the QM cron task wku_1b3b7c0f2001csKdmLEsOh0vRt.

## Human boundary

- The human is out of the nightly loop for routine authoring, review, and merge.
- The human only handles governance/high-risk sign-offs (`decision:human`) and
  reads the 07:00 digest. Overnight work continues in the gate-exempt prep lane
  while a human decision is pending.

## Authority

- Owner instruction, 2026-11-07: authors auto-open PRs; the QM reviews with
  Kilo CRITICAL/WARNING + A6/A7 and merges regular PRs; the human only signs
  high-risk/governance items.
- Owner instruction, 2026-11-06: v2 adopted the QM role and A6/A7 review.
- The Owner may revoke or change this policy at any time; the QM must stop when
  paused.
