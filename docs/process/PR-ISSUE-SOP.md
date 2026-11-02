# PR and Issue Triage SOP (v1)

Status: active for the 8-hour automated review gate. This document is the only
allowed procedure for that gate. If a case is not covered here, do nothing and
report the ambiguity; do not improvise.

## 0. Invariants

- One action per item per run. Do not mass-comment.
- Every automated comment starts with a marker:
  `<!-- triage:v1 state=<state> head=<sha-or-issue> -->`.
  If the last comment has the same marker, skip the comment.
- Never merge without all gates in section 3.
- Never close an issue without evidence that every acceptance item is met.
- Never self-approve a PR authored by the reviewing session; use `qa-verifier`.
- High-risk changes require two human approvals; agent review is not human
  sign-off.

## 1. Inventory

1. `git fetch origin --prune`; record `origin/main` SHA.
2. List open PRs and issues via the GitHub API.
3. For each PR, record: number, author, head SHA, base, draft, mergeable,
   `mergeable_state`, labels, `updated_at`, linked issue.
4. For each issue, record: number, title, labels, assignees, comments, updated_at,
   linked PRs.
5. Process PRs first, then issues. Report in the same order.

## 2. PR decision table

Evaluate top to bottom; first matching row wins.

| Condition | Label | Action | Merge |
|---|---|---|---|
| Draft | `status:in-progress` | Comment only if the marker is absent; wait | No |
| Head/updated_at changed in the last 10 minutes | `status:in-progress` | Wait for the next run | No |
| Latest CI run for the exact head is missing, pending, or failed | `status:blocked` | Comment failed jobs; wait | No |
| `mergeable` is not true or `mergeable_state` is not `clean` | `status:blocked` | Comment conflict/rebase request | No |
| No linked issue (`Closes #`/`Refs #`), except Dependabot PRs | `status:blocked` | Comment the missing link | No |
| Size >400 and no `size:justified`; or >800 without a documented exception | `status:blocked` | Comment size policy | No |
| DCO missing on a non-merge commit | `status:blocked` | Comment `git commit -s --amend` | No |
| No `review-record: v1` for the exact head, or head changed after the record | `status:needs-review` | Run a read-only `qa-verifier`; post its record | No |
| Review verdict `REQUEST_CHANGES` with blocking findings | `status:changes-requested` | Comment the blocking findings | No |
| High-risk and fewer than two human approvals | `status:blocked` | Comment the missing human approvals | No |
| All gates in section 3 pass | `status:ready-to-merge` | Merge per section 4 | Yes |

## 3. Gate suite

All checks are against the exact head SHA.

### GitHub checks

The latest workflow run for the head SHA must have these jobs successful:
`pr-title`, `dco`, `privacy`, `pr-size`, `CI gate`, and every `test` matrix leg
(Ubuntu/Windows, Python 3.11/3.12/3.13). A cancelled attempt or an older green
run does not count.

### Local checks

Run in a temporary worktree at the head SHA:

```bash
uv sync --all-packages --locked
uv run ruff check .
uv run ruff format --check .
uv run mypy -p doc_harness.contracts -p doc_harness.audit
uv run lint-imports
uv run pytest -q
uv run pytest packages/doc-harness-contracts/tests -q \
  --cov=doc_harness.contracts --cov-fail-under=90 --cov-report=term-missing
uv run pytest packages/doc-harness-audit/tests -q \
  --cov=doc_harness.audit --cov-fail-under=85 --cov-report=term-missing
uv run python scripts/export_schema.py
git diff --exit-code schema/
uv run python scripts/check_schema_compat.py --base origin/main --require-base
uv run python scripts/check_privacy.py
uv run python scripts/perf_gate.py
```

Build and clean-wheel smoke are required when packages, contracts, schema, or
dependencies change.

### Review record

A valid record is a PR comment containing:

```text
review-record: v1
reviewer: <name/session, not the author>
author: <author>
head_sha: <exact head SHA>
verdict: APPROVE | REQUEST_CHANGES
scope: ...
not_reviewed: ...
evidence: ...
blocking: <number>
```

Any new commit invalidates the record; re-review from the new head.

### High-risk

License/provenance, L3/verdict semantics, breaking schema, P0 rule changes,
LLM/network/credentials, benchmark methodology, and governance changes require
two human approvals before merge.

## 4. Merge protocol

Merge only when the table says `ready-to-merge` and all of these are true:

- non-draft, mergeable clean;
- all GitHub and local gates pass;
- an `APPROVE` review record exists for the exact head;
- the size label is correct;
- there is no unresolved blocking review comment.

Use a squash merge (the repository rejects merge/rebase merges). The commit
message must include the review evidence and:

```text
Signed-off-by: ralf003 <ralf003@users.noreply.github.com>
```

After merge:

1. Verify the main-branch CI run for the merge SHA is green.
2. If main CI fails, report immediately and propose a revert or hotfix; never
   force-push.
3. Confirm the head branch was auto-deleted.
4. Remove `status:*` labels from the merged PR if present.

## 5. Issue decision table

Evaluate top to bottom; first matching row wins. Do not close unless the
condition explicitly says close.

| Condition | Label | Action |
|---|---|---|
| Missing a type, priority, or size label | `status:needs-triage` | Add the missing labels; comment only if the gap is ambiguous |
| Missing acceptance criteria | `status:needs-acceptance` | Comment the acceptance template; keep open |
| Linked PR is open | `status:in-progress` | Comment the link; keep open |
| Linked PR merged and every acceptance item is evidenced | `status:resolved` | Comment the evidence; close |
| Duplicate or explicitly superseded, with a concrete superseding issue/PR | `duplicate` | Comment the evidence; close |
| Blocked by another open issue | `status:blocked` | Comment the dependency; keep open |
| No activity for 30+ days | `status:stale` | Comment the stale notice; keep open |
| None of the above | (no status label) | Leave unchanged; report |

Sprint 1 issues must always have one `prio:*`, one `size:*`, and `sprint-1`.
Every issue must have one type label (`bug`, `docs`, `ci`, `contracts`,
`rules`, `benchmark`, `ledger`, `security`, or `enhancement`).

## 6. Labels

Use these status labels (create them once if missing):

| Label | Meaning |
|---|---|
| `status:in-progress` | Draft, actively edited, or awaiting the next run |
| `status:blocked` | Mechanical/CI/human block; details in the comment |
| `status:needs-review` | CI green, independent review record missing |
| `status:changes-requested` | Review found blocking findings |
| `status:ready-to-merge` | All gates pass; merge now |
| `status:needs-triage` | Missing type/priority/size or acceptance information |
| `status:needs-acceptance` | Issue lacks testable acceptance criteria |
| `status:stale` | No activity for 30+ days; not auto-closed |
| `status:resolved` | Acceptance evidenced; comment then close |

## 7. Comment templates

PR blocked:

```text
<!-- triage:v1 state=blocked head=<sha> -->
Automated gate: this PR is not ready to merge. Blocking condition: <specific>.
Fix it, push a new head, and wait for the next 8-hour run. Do not merge until
all gates and an APPROVE review record for the new head are present.
```

PR needs review:

```text
<!-- triage:v1 state=needs-review head=<sha> -->
CI is green for this head, but no independent review record exists. A qa-verifier
review is required before merge.
```

PR changes requested:

```text
<!-- triage:v1 state=changes-requested head=<sha> -->
Blocking findings:
- <file:line: issue>
No merge until these are fixed and re-reviewed on the new head.
```

PR merged:

```text
<!-- triage:v1 state=merged head=<sha> -->
Merged as <merge-sha>. Main CI: <status>. Head branch: <auto-deleted or left>.
```

Issue needs acceptance:

```text
<!-- triage:v1 state=needs-acceptance -->
Please add a testable acceptance section: command or check, expected evidence,
and definition of done. The issue will not be scheduled until it is present.
```

Issue resolved:

```text
<!-- triage:v1 state=resolved pr=#<n> -->
Resolved by #<n> (merged <sha>): <evidence>. Closing because every acceptance
item is satisfied.
```

Issue stale:

```text
<!-- triage:v1 state=stale -->
No activity for 30+ days. Is this still relevant? Comment to keep it open. This
label does not auto-close the issue.
```

## 8. Report format

```text
main=<sha> main-ci=<status>
PR #<n> <title>: <state> -> <action>; gates=<pass/fail>; review=<verdict/none>
Issue #<n> <title>: <state> -> <action>
```

If there are no open items: `no open PRs or issues; main=<sha>; main CI=<status>`.
