# PR and Issue Triage SOP (v1)

Status: active operational runbook for the 8-hour review gate. It implements the
existing rules; it does not create approval authority.

**Precedence:** `GOVERNANCE.md` > `docs/process/WORKING-AGREEMENTS.md` >
`docs/process/REVIEW.md` > `docs/process/CI.md` > this runbook. If this document
conflicts with a governing document, the governing document wins and this
runbook is wrong.

**Automation limit:** the gate may merge regular PRs and close issues only when
this runbook says so. It must never automate high-risk or governance changes;
those require the human approvals in section 3.5. Agent review is never human
sign-off.

## 0. Invariants

- One triage decision per item per run; applying a label plus one comment is one
  decision, not two.
- Every automated comment starts with the marker:
  `<!-- triage:v1 state=<state> item=<pr|issue>-<number> head=<sha|none> -->`.
  Deduplicate against **any** prior comment with the same marker, not just the
  last comment.
- Never merge without all gates in section 3.
- Never close a resolved issue without acceptance evidence. Duplicate or
  superseded issues use the separate rule in section 5.
- Never self-approve; use a different session/identity, preferably `qa-verifier`.
- Never use admin bypass or force-push. If a break-glass action is unavoidable,
  stop and require a human decision recorded in `docs/process/signoffs/`.
- Set exactly one `status:*` label; remove the previous status label when the
  state changes.

## 1. Inventory

1. `git fetch origin --prune`; record `origin/main` SHA.
2. List open PRs and issues via the GitHub API with `per_page=100`; paginate
   until exhausted. Required token scopes: repository read, pull-request read,
   issue read, checks read, actions read.
3. For each PR record: number, author login, head SHA, head ref, base, draft,
   `mergeable`, `mergeable_state`, labels, `pushed_at`, linked issue.
4. For each issue record: number, title, labels, assignees, comments, updated_at,
   linked PRs.
5. Process PRs first, then issues, then report in the same order.

## 2. PR decision table

Evaluate top to bottom; the first matching row wins. The final row is mandatory;
if no row matches, do not merge and report the ambiguity.

| # | Condition | Label | Action | Merge |
|---:|---|---|---|---|
| 1 | Draft | `status:in-progress` | Comment only if the marker is absent; wait. If idle >21 days, comment and escalate to a human; do not auto-close. | No |
| 2 | Head SHA or `pushed_at` changed after the review record | `status:needs-review` | Treat the record as stale; re-review the new head | No |
| 3 | Latest CI run for the exact head is missing, pending, or its conclusion is not `success` (failure, cancelled, timed_out, neutral, skipped, action_required) | `status:blocked` | Comment the run/job status; wait | No |
| 4 | `mergeable` is not true or `mergeable_state` is not `clean` | `status:blocked` | Comment the conflict/rebase request | No |
| 5 | No linked issue (`Closes #`/`Refs #`), except Dependabot PRs | `status:blocked` | Comment the missing link | No |
| 6 | Size >400 without `size:justified`; or >800 without a recorded bootstrap/signoff exception | `status:blocked` | Comment the size policy and the exact `check_pr_size.py` result | No |
| 7 | DCO missing on a non-merge commit | `status:blocked` | Comment `git commit -s --amend` or rebase with sign-off | No |
| 8 | No valid review record for the exact head | `status:needs-review` | Run a read-only `qa-verifier` review and post its record | No |
| 9 | Review record is `REQUEST_CHANGES`, or is `COMMENT` with blocking findings, or is internally contradictory | `status:changes-requested` | Comment the blocking findings | No |
| 10 | High-risk and the required human approvals are missing | `status:blocked` | Comment the missing approvals; leave open | No |
| 11 | All gates pass, valid `APPROVE` record with `blocking: 0` | `status:ready-to-merge` | Merge per section 4 | Yes |
| 12 | None of the above | `status:blocked` | Report the ambiguity; do not act | No |

A **valid review record** must contain the exact head SHA, a reviewer different
from the author (GitHub login and session identity), a verdict of `APPROVE`,
`REQUEST_CHANGES`, or `COMMENT`, a blocking count with links, and the scope. It
is valid only when:

- `APPROVE` implies `blocking: 0`;
- `REQUEST_CHANGES` implies `blocking: > 0`;
- `COMMENT` never authorizes a merge unless it explicitly says `approve` and
  `blocking: 0`; otherwise treat it as `needs-review`.

If the record is malformed or contradictory, treat it as absent.

## 3. Gate suite

All checks are against the exact head SHA.

### 3.1 GitHub checks

The latest workflow run for the head SHA must have these jobs successful:
`pr-title`, `dco`, `privacy`, `pr-size`, `CI gate`, and every existing test leg.
The matrix is exactly: Ubuntu 3.11/3.12/3.13 and Windows 3.11/3.13 (five legs).
Do not wait for a nonexistent Windows 3.12 leg.

`CI gate` is the aggregation check. Branch protection is unavailable on the
current private free-plan repository (API 403), so these checks are enforced by
this gate, not by GitHub.

### 3.2 Local checks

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
uv run python benchmark/run.py
uv build --all-packages
```

Always run the clean-wheel smoke and `benchmark/run.py`; CI runs them on every
PR. The wheel smoke must exercise both `python -m doc_harness.audit.cli` and the
`doc-harness` console entry point.

### 3.3 Size measurement

Use `scripts/check_pr_size.py` as the source of truth: changed lines, exclusions
(`schema/`, `tests/fixtures/`, `uv.lock`, `LICENSE-docs`), the 400/800 thresholds,
and the `size:justified`/`size:bootstrap` labels. `size:S/M/L` is a separate
person-day estimate and is not a line-count gate.

### 3.4 Review record and head drift

Record schema:

```text
review-record: v1
reviewer: <name/session, not the author>
reviewer_login: <github login>
author: <github login>
head_sha: <exact head SHA>
verdict: APPROVE | REQUEST_CHANGES | COMMENT
scope: ...
not_reviewed: ...
evidence: ...
blocking: <number and links>
```

Exceptions to "new head invalidates the record", matching
`WORKING-AGREEMENTS.md`:

- **Rebase only:** if the diff hash is unchanged, record the new head SHA and the
  diff hash; a full re-review is not required.
- **Administrative signoff commit:** a commit that only adds/updates a signoff
  record may keep the signoff for its parent `signed_head_sha`; it must state
  that no substantive change is present.

### 3.5 High-risk changes

High-risk means any of: breaking schema, L3/verdict semantics, P0 rule changes,
parser/MCP/network/LLM/credentials, release/license, benchmark methodology,
vendored code, security, governance.

Map these to `risk:contract`, `risk:license`, `risk:privacy`, `security`, and the
paths `_vendor/`, `schema/`, `.github/workflows/`, and release/signing files.
When uncertain, treat the change as high-risk.

High-risk requires two human approvers outside the author, including at least one
maintainer and one external expert. Governance changes use the solo-maintainer
bootstrap: one maintainer + independent review record + a 7-day public comment
period + a record in `docs/process/signoffs/`; the record must state that the
two-human rule is deferred. Agent review is never human approval.

## 4. Merge protocol

Merge only when the table says `status:ready-to-merge` and all of these are true:

- non-draft, mergeable clean;
- all GitHub and local gates pass;
- a valid `APPROVE` record for the exact head, with `blocking: 0`;
- the size label is correct;
- no unresolved blocking review comment.

Hard prohibitions: no admin bypass, no force-push, no direct push to `main`, no
merge during an active author edit. Use a squash merge (the repository rejects
merge/rebase merges). The commit message must include the review evidence and:

```text
Signed-off-by: ralf003 <ralf003@users.noreply.github.com>
```

After merge:

1. Verify the main-branch CI run for the merge SHA is green.
2. If main CI fails, report immediately and propose a revert/hotfix; never
   force-push.
3. Confirm the head branch was auto-deleted.
4. Replace `status:*` with no status label (merged PRs need no status).

## 5. Issue decision table

Evaluate top to bottom; first match wins. Do not close unless the row says close.

| # | Condition | Label | Action | Close |
|---:|---|---|---|---|
| 1 | Missing type, priority, or size on a Sprint 1 issue | `status:needs-triage` | Add the missing labels | No |
| 2 | Security issue or `security` label | `security` | Do not discuss details publicly; point to `SECURITY.md` private reporting and escalate to the maintainer | No |
| 3 | Missing acceptance criteria | `status:needs-acceptance` | Comment the acceptance template | No |
| 4 | Linked PR is open | `status:in-progress` | Comment the link | No |
| 5 | Linked PR merged and every acceptance item has evidence | `status:resolved` | Comment the `acceptance-evidence` block | Yes |
| 6 | Duplicate or explicitly superseded, with a concrete superseding issue/PR | `duplicate` | Comment the evidence and reference | Yes |
| 7 | Blocked by another open issue | `status:blocked` | Comment `Blocked by #N` | No |
| 8 | No activity for 30+ days | `status:stale` | Comment the stale notice; remove the label on new activity | No |
| 9 | None of the above | (none) | Leave unchanged | No |

Sprint 1 issues must have one `prio:*`, one `size:*`, and `sprint-1`. A type label
is one of: `bug`, `docs`, `documentation`, `ci`, `contracts`, `rules`,
`benchmark`, `ledger`, `security`, `enhancement`, `dependencies`,
`github_actions`, `accessibility`. Do not require a type that does not fit;
report the gap instead.

Acceptance evidence must be deterministic enough to check:

```text
acceptance-evidence:
- [x] <acceptance item>: <command/check> -> <result>
- [ ] <remaining item>: <why it is not met>
```

If any box is unchecked or the evidence is ambiguous, keep the issue open.

## 6. Labels

Set exactly one `status:*` label; remove the previous one.

| Label | Meaning |
|---|---|
| `status:in-progress` | Draft, actively edited, or linked to an open PR |
| `status:blocked` | Mechanical/CI/human block; details in the comment |
| `status:needs-review` | CI green; valid independent review record missing |
| `status:changes-requested` | Review found blocking findings |
| `status:ready-to-merge` | All gates pass; eligible for squash merge |
| `status:needs-triage` | Missing type/priority/size or acceptance information |
| `status:needs-acceptance` | Issue lacks testable acceptance criteria |
| `status:stale` | No activity for 30+ days; not auto-closed |
| `status:resolved` | Acceptance evidenced; comment then close |

## 7. Comment templates

Use the marker exactly; `<head>` is the exact head SHA or `none`.

PR blocked:

```text
<!-- triage:v1 state=blocked item=pr-<n> head=<sha> -->
Automated gate: this PR is not ready to merge. Blocking condition: <specific>.
<blocker-specific fix: push a new head, rebase, add a label, fix DCO, or obtain review>.
Do not merge until all gates and a valid APPROVE review record for the new head exist.
```

PR needs review:

```text
<!-- triage:v1 state=needs-review item=pr-<n> head=<sha> -->
CI is green for this head, but no valid independent review record exists. A
qa-verifier review is required before merge.
```

PR changes requested:

```text
<!-- triage:v1 state=changes-requested item=pr-<n> head=<sha> -->
Blocking findings:
- <file:line: issue>
No merge until these are fixed and re-reviewed on the new head.
```

PR merged:

```text
<!-- triage:v1 state=merged item=pr-<n> head=<sha> -->
Merged as <merge-sha>. Main CI: <status>. Head branch: <auto-deleted or left>.
```

Issue needs acceptance:

```text
<!-- triage:v1 state=needs-acceptance item=issue-<n> head=none -->
Please add a testable acceptance section: command or check, expected evidence,
and definition of done. The issue will not be scheduled until it is present.
```

Issue resolved:

```text
<!-- triage:v1 state=resolved item=issue-<n> head=none -->
Resolved by #<pr> (merged <sha>). Acceptance evidence:
- [x] <item>: <command/check> -> <result>
Closing because every acceptance item is evidenced.
```

Issue stale:

```text
<!-- triage:v1 state=stale item=issue-<n> head=none -->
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

## 9. Change control

Changes to this runbook follow the same process-change rules as other process
documents. It is subordinate to `GOVERNANCE.md` and `WORKING-AGREEMENTS.md`; a
conflict is a bug in this document, not an authorization to bypass the governing
rules.
