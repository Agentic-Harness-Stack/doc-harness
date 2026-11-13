# Issue triage

Status: active, 2026-11-08. The repository, not a Kilo session, owns the timer.

## Schedule

`.github/workflows/issue-triage.yml` runs:

- hourly at `:17 UTC` (`schedule`), so the 8h claim lease is enforced promptly;
- on issue `opened`/`reopened`/`edited`/`labeled`/`unlabeled`;
- on `issue_comment` creation (claims start `status:in-progress`);
- when a pull request closes (a merge can require acceptance);
- manually with `workflow_dispatch` and `dry_run`.

The job runs `scripts/triage_issues.py` with `issues: write`; it never edits
source, merges, or closes an issue.

## Labels

| Label | Meaning |
|---|---|
| `epic` | multi-issue outcome; excluded from agent selection |
| `tracking` | long-lived tracker; excluded from agent selection |
| `agent:ready` | actionable and ready for a nightly claim |
| `agent:blocked` | waiting on owner/dependency |
| `status:needs-triage` | no owner/priority/route yet |
| `status:tracking` | epic/tracker status |
| `status:in-progress` | a claim/branch exists |
| `status:blocked` | claim expired or dependency missing |
| `status:stale` | in-progress without owner/PR for 7 days |
| `status:needs-acceptance` | linked PR merged; acceptance evidence pending |

Exactly one `status:*` label is kept; the timer removes the others.

## Rules

- A fresh `nightly-claim`, assignee, or open `Closes/Refs #N` PR becomes
  `status:in-progress`.
- A `nightly-claim` older than **8 hours** with no open PR becomes
  `status:blocked` and gets a claim-expired comment. Re-claim with a fresh
  `nightly-claim` after fixing the blocker.
- `status:in-progress` with no assignee and no open PR for **7 days** becomes
  `status:stale`.
- An open issue with a merged `Closes #N` PR becomes `status:needs-acceptance`.
  `Refs #N` only counts when the PR is still open (`status:in-progress`). The
  timer never auto-closes. Close only with
  command/check evidence.
- `epic`/`tracking` issues are never routed to `agent:ready`.
- Priority P0/P1 issues with no `agent:*` label and no route get `agent:ready`.
- Comments are idempotent: each state carries a marker, so repeat runs do not
  duplicate them.

## Current queue (2026-11-13)

Open issues: **1** (`#134`, owner decision) via
`GET /search/issues?q=repo:Agentic-Harness-Stack/doc-harness+is:issue+is:open`
(2026-11-13T17:44Z), and open PRs: **0 excluding #133**
(`GET /pulls?state=open`, same time).
All issues in the 2026-11-08 snapshot below are closed; `#103` merged, `#119`
merged as `#120`, and `#108` was completed by `#132`. The table is kept as a
historical snapshot.

## Historical queue (2026-11-08)

| Issue | Classification |
|---|---|
| #86, #89 | `epic`, `status:tracking` |
| #57 | `tracking`, `status:tracking` |
| #98 | `status:in-progress` (PR #103) |
| #101 | `status:needs-acceptance` (PR #102) |
| #107 | `status:needs-acceptance` (PR #109) |
| #108 | `status:blocked` (claim expired, no PR) |
| #103 | PR, not an issue; `agent:fix`, owner merge gate |
| #119 | this triage implementation |

## Owner/agent handoff

- Nightly selects `agent:ready` + priority; it must post a `nightly-claim` with
  branch and expiry, and open a PR before the TTL.
- A claim without a PR after the TTL is released, not silently retried.
- The owner can always `hold` a PR/issue; the timer does not override `hold`.
