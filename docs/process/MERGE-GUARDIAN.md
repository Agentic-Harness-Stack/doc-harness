# Operating model: agent review gate (policy v7)

Status: active, 2026-11-07. Supersedes Merge Guardian v1 and Quality Manager
v2/v5/v6. Precedence: `GOVERNANCE.md` > `WORKING-AGREEMENTS.md` > this file >
`REVIEW.md`/`CI.md`/`PR-ISSUE-SOP.md`/`WORKING-DISCIPLINE.md`. This file is the canonical merge policy;
other process documents must defer to it for approval, review evidence, and merge
method.

## Decision

- **No per-PR human approval is required.** The merge gate is an independent
  agent review plus deterministic CI.
- The human owner keeps `hold`/veto, policy sign-off, and incident authority; the
  owner does not approve routine PRs.
- Removing human approval is not removing approval. Every merge needs a valid
  `review-record: v1` bound to the exact head SHA.

## Independence

- Author session and reviewer session must differ.
- `qa-verifier` (A6) and `code-reviewer` (A7) are independent read-only roles;
  neither edits the PR.
- Kilo Code Review is advisory in the ruleset, but its CRITICAL/WARNING
  counts are still a hard merge gate. A successful check run is not evidence
  that `CRITICAL=0`/`WARNING=0`; the review record must state both.
- The Quality Manager (QM) merges; it does not author the same PR. If the QM
  runs under the same GitHub login as an agent author, its review record must
  name distinct sessions and say `reviewer_kind: agent`; it never counts as a
  human approval.

## Review record v1

The QM posts this as a PR review/comment on the exact head. Missing, stale,
malformed, or contradictory records block merge.

```text
review-record: v1
reviewer: <role/session>
reviewer_login: <github login>
reviewer_session: <session id>
reviewer_kind: agent | human
author: <github login>
author_session: <session id>
head_sha: <exact head SHA>
verdict: APPROVE | REQUEST_CHANGES | COMMENT
a6: PASS | FAIL
a7: PASS | FAIL
kilo_critical: <int>
kilo_warning: <int>
scope: <files/areas reviewed>
not_reviewed: <explicit exclusions>
evidence: <commands + results, review report path>
blocking: <count and links>
```

`APPROVE` requires `blocking: 0`, `a6: PASS`, `a7: PASS`, `kilo_critical: 0`,
`kilo_warning: 0` (or a dated owner waiver linked in `blocking` for a specific
warning). A6 and A7 evidence may be carried in the same record; the reviewer
session must differ from the author. Only `APPROVE` authorizes merge. `COMMENT`
is never approval.

Enforcement status (2026-11-13): `scripts/check_review_record.py` requires
`kilo_warning: 0` and `blocking: 0`; the dated-waiver path above is not yet
enforced. See `RELEASE-READINESS.md` known issues.

## Risk tiers

| Tier | Examples | Review requirement |
|---|---|---|
| R0 low | docs, synthetic fixtures, tests-only | independent review with A6+A7 evidence + CI |
| R1 code | audit/CLI/contracts consumers | independent review with A6+A7 evidence |
| R2 high | `packages/doc-harness-contracts/`, `schema/`, `.github/`, `docs/process/`, release/license/security, L3, breaking changes | independent review with A6+A7 evidence + owner policy sign-off + rollback plan |

R2 does not require a human per-PR approval. It requires an owner-approved policy
decision recorded once, plus the automated gate. If a change is irreversible or
outside the approved policy, stop and request an owner decision.

## Merge gate

All conditions are required:

1. PR is open, not draft, base `main`, from this repository.
2. No `hold` label; `DOC_HARNESS_MERGE_PAUSE=1` is unset.
3. Latest exact-head checks pass: `CI gate`, `review-gate`, DCO, PR title,
   privacy, license, size, and every test leg. Kilo is advisory and must be
   recorded as C/W 0 in the review record. Dependency-bot PRs are exempt from
   Kilo, so `review-gate` posts success from the bot exemption; that exemption
   affects the check only, and condition 4 still requires a valid record.
4. `review-record: v1` is valid for the head, with `APPROVE` and `blocking: 0`.
5. GitHub `mergeable=true` / `mergeable_state=clean`.
6. Size is within the 800-line hard gate; 400–800 needs `size:justified` with a
   split rationale. This policy may merge those PRs.
7. R2 paths have a current owner policy sign-off and rollback note.

Use the repository's configured merge method, pinned to the head SHA. The current
repository allows **rebase merges only**; the QM must use `rebase` until the
repository setting and this policy are changed together. Squash is not a valid
current instruction. Never force-push, bypass checks, or merge an active edit.

After merge: verify main CI on the merge SHA, confirm branch deletion, and post
one audit comment with policy version, head, checks, review record, A6/A7, Kilo
counts, and merge SHA.

## Automation and audit

- `review-gate` validates the review record on the PR head; it is live (#132,
  `369cb4a`) and required by ruleset `26587270`. The QM posts the record.
- `commit-lint` checks every commit because rebase merge preserves commit
  messages; PR-title validation alone is insufficient.
- Audit log: `%TEMP%\kilo\dh-quality\<UTC date>.md` plus the PR comment.
- Pause one PR with `hold`; pause all with `DOC_HARNESS_MERGE_PAUSE=1`.
- Maximum one merge per QM run. Any 403/405/409 is reported, not retried.
- Rollback: pause QM, disable the `main-protection` ruleset if necessary, record
  the incident and re-enable protection the same day. Never rewrite `main`.

## Change control

Changes to this policy need an R2 review, an owner instruction/sign-off record,
and a linked issue. A policy change without a sign-off record is a process bug,
not an authorization to merge.
