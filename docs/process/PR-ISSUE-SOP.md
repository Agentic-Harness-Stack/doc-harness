# PR and Issue Triage SOP (v1)

Status: v1 operational runbook, active after merge. Owner: @ralf003; date:
2026-11-02. Scheduled issue routing: `docs/process/ISSUE-TRIAGE.md`. It implements the existing rules; it does not create approval
authority.

**Precedence:** `GOVERNANCE.md` > `WORKING-AGREEMENTS.md` >
`MERGE-GUARDIAN.md` > `REVIEW.md` > `CI.md` > this runbook >
`WORKING-DISCIPLINE.md`. If this document
conflicts with a governing document, the governing document wins and this
runbook is wrong.

**Automation limit:** the gate may merge regular PRs and close issues only when
this runbook says so. It must never automate R2/governance changes without the
an independent review with A6/A7 evidence and owner policy sign-off in section 3.5. Agent review is
the approval gate; it is not a human signature where law requires one.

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
- Keep at most one `status:*` label; replace the previous status label when the
  state changes. A merged PR has no `status:*` label; a resolved issue retains
  `status:resolved` as its terminal label.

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
| 2 | Head SHA or `pushed_at` changed after the review record, unless the §3.4 rebase-only or administrative-signoff exception applies | `status:needs-review` | Apply the §3.4 exception (record new head + diff hash / `signed_head_sha`) or re-review the new head | No |
| 3 | Latest CI run for the exact head is missing, pending, or its conclusion is not `success` (failure, cancelled, timed_out, neutral, skipped, action_required) | `status:blocked` | Comment the run/job status; wait | No |
| 4 | `mergeable` is not true or `mergeable_state` is not `clean` | `status:blocked` | Comment the conflict/rebase request | No |
| 5 | No linked issue (`Closes #`/`Refs #`), except Dependabot PRs | `status:blocked` | Comment the missing link | No |
| 6 | Size >400 without `size:justified`; or >800 without a recorded bootstrap/signoff exception | `status:blocked` | Comment the size policy and the exact `check_pr_size.py` result | No |
| 7 | DCO missing on a non-merge commit | `status:blocked` | Comment `git commit -s --amend` or rebase with sign-off | No |
| 8 | No valid review record for the exact head, including malformed/contradictory records and a valid `COMMENT` with `blocking: 0` | `status:needs-review` | Run a read-only `qa-verifier` review and post its record | No |
| 9 | Review record is `REQUEST_CHANGES`, or is `COMMENT` with `blocking: > 0` | `status:changes-requested` | Comment the blocking findings | No |
| 10 | R2 change and the required independent review with A6/A7 evidence AND owner policy sign-off are missing | `status:blocked` | Comment the missing reviews/sign-off; leave open | No |
| 11 | All gates pass, valid `APPROVE` record with `blocking: 0` | `status:ready-to-merge` | Merge per section 4 | Yes |
| 12 | None of the above | `status:blocked` | Report the ambiguity; do not act | No |

A **valid review record** must contain the exact head SHA, a reviewer that is a
different session from the author, a verdict of `APPROVE`, `REQUEST_CHANGES`, or
`COMMENT`, a blocking count with links, and the scope. It is valid only when:

- `APPROVE` implies `blocking: 0` and is the only verdict that authorizes merge;
- `REQUEST_CHANGES` implies `blocking: > 0`;
- `COMMENT` is a review but never an approval: `blocking: 0` maps to
  `status:needs-review`, and `blocking: > 0` maps to `status:changes-requested`.

Malformed or contradictory records, and records whose reviewer session is the
author session, are treated as absent.

## 3. Gate suite

All checks are against the exact head SHA.

### 3.1 GitHub checks

The latest CI workflow run for the head SHA must have these jobs successful:
`pr-title`, `dco`, `privacy`, `license`, `pr-size`, `CI gate`, and every
existing test leg. The separate Review gate workflow must also post a
successful `review-gate` check for the same head. `commit-lint` runs inside
`CI gate`.
The matrix is exactly: Ubuntu 3.11/3.12/3.13 and Windows 3.11/3.13 (five legs).
Do not wait for a nonexistent Windows 3.12 leg.

`CI gate` is the aggregation check. The active `main-protection` ruleset
(`26587270`) requires `CI gate` and `review-gate`; `Kilo Code Review` is
advisory. `commit-lint` is live under `CI gate` (#116) and `review-gate` is live
(#132, `369cb4a`). The repository currently allows rebase merges only.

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
VENV_DIR="$(mktemp -d)"
python -m venv "$VENV_DIR/dh-venv"
if [ -f "$VENV_DIR/dh-venv/bin/python" ]; then
  PY="$VENV_DIR/dh-venv/bin/python"
  DH="$VENV_DIR/dh-venv/bin/doc-harness"
else
  PY="$VENV_DIR/dh-venv/Scripts/python.exe"
  DH="$VENV_DIR/dh-venv/Scripts/doc-harness.exe"
fi
"$PY" -m pip install dist/*.whl
"$PY" -m doc_harness.audit.cli --version
"$DH" --version
"$PY" scripts/check_cli_smoke.py
"$PY" scripts/check_cli_smoke.py --exe "$DH"
```

Always run the clean-wheel smoke and `benchmark/run.py`; CI runs them on every
PR. The wheel smoke must exercise both `python -m doc_harness.audit.cli` and the
`doc-harness` console entry point. The exact cross-platform steps are in
`.github/workflows/ci.yml` ("Wheel smoke test"); do not substitute a skipped
build when packages, contracts, schema, or dependencies change.

### 3.3 Size measurement

Use `scripts/check_pr_size.py` as the source of truth: changed lines, exclusions
(`schema/`, `tests/fixtures/`, `uv.lock`, `LICENSE-docs`), the 400/800 thresholds,
and the `size:justified`/`size:bootstrap` labels. `size:bootstrap` is a one-time
exception; record the rationale in the PR body. `size:S/M/L` is a separate
person-day estimate and is not a line-count gate.

### 3.4 Review record and head drift

Record schema:

```text
review-record: v1
reviewer: <role/session>
reviewer_login: <github login of the reviewer>
reviewer_session: <reviewer session id>
reviewer_kind: agent | human
author: <github login>
author_session: <author session id>
a6: PASS | FAIL
a7: PASS | FAIL
kilo_critical: <int>
kilo_warning: <int>
diff_hash: <diff sha256; required for a rebase-only refresh>
signed_head_sha: <parent head; required for an administrative signoff commit>
head_sha: <exact head SHA>
verdict: APPROVE | REQUEST_CHANGES | COMMENT
scope: ...
not_reviewed: ...
evidence: ...
blocking: <number and links>
```

The existing `REVIEW.md` template is valid as-is for the default distinct-login
case; the extra fields are extensions required only for the exceptions below.

Independence rule:

- Default: `reviewer_login` must differ from `author`; the gate verifies the
  comment author login via the GitHub API.
- Agent QM exception: the same GitHub login is allowed only when
  `reviewer_session != author_session`, `reviewer_kind: agent`, and the record
  is posted by that login. This is an agent review, never a human approval.
- Same login without distinct session fields, or the same session as the author,
  is treated as `status:needs-review` (not silently accepted).
- `APPROVE` requires `blocking: 0`, `a6: PASS`, `a7: PASS`,
  `kilo_critical: 0`, and `kilo_warning: 0` (or a dated owner waiver link).

Exceptions to "new head invalidates the record", matching
`WORKING-AGREEMENTS.md`:

- **Rebase only:** if the diff hash is unchanged, record the new head SHA and the
  diff hash; a full re-review is not required.
- **Administrative signoff commit:** a commit that only adds/updates a signoff
  record may keep the signoff for its parent `signed_head_sha`; it must state
  that no substantive change is present.

Enforcement status (2026-11-13): `scripts/check_review_record.py` currently
accepts exact-head records only and requires `kilo_critical: 0`,
`kilo_warning: 0`, and `blocking: 0`. The two refresh exceptions above are
documented but not yet enforced; see `RELEASE-READINESS.md` known issues.

### 3.5 High-risk changes

High-risk means any of: breaking schema, L3/verdict semantics, P0 rule changes,
parser/MCP/network/LLM/credentials, release/license, benchmark methodology,
vendored code, security, governance.

Map these to `risk:contract`, `risk:license`, `risk:privacy`, `security`, and the
paths `packages/doc-harness-contracts/`, `schema/`, `.github/`, `docs/process/`,
`packages/doc-harness-audit/src/doc_harness/audit/_vendor/**`, and release/signing
files.
When uncertain, treat the change as high-risk.

R2 changes require an independent review with A6/A7 evidence plus an
owner policy sign-off and rollback note in `docs/process/signoffs/`. There is no
per-PR human approval requirement; the owner may still `hold`/veto. L3 execution
and legally required release/license approvals remain separate, recorded
decisions. Governance changes need an owner instruction and sign-off; the owner
may waive the 7-day comment period explicitly.

## 4. Merge protocol

Merge only when the table says `status:ready-to-merge` and all of these are true:

- non-draft, mergeable clean;
- all GitHub and local gates pass;
- a valid `APPROVE` record for the exact head, with `blocking: 0`, A6/A7 PASS,
  and Kilo C/W=0;
- `scripts/check_pr_size.py` reports a pass (`size:justified`/`size:bootstrap`
  are applied where required);
- no unresolved blocking review comment.

Hard prohibitions: no admin bypass, no force-push, no direct push to `main`, no
merge during an active author edit. Use the repository's configured merge method
(currently **rebase**, pinned to the head SHA); squash is disabled. The merge
message must include the review evidence and:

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
| 1 | Missing a type label; or a Sprint 1 issue missing `prio:*`/`size:*`/`sprint-1` | `status:needs-triage` | Add the missing labels; report a gap no label can express | No |
| 2 | Security issue or `security` label | `status:blocked` + `security` | Do not discuss details publicly; point to `SECURITY.md` private reporting and escalate to the maintainer | No |
| 3 | Missing acceptance criteria | `status:needs-acceptance` | Comment the acceptance template | No |
| 4 | Linked PR is open | `status:in-progress` | Comment the link | No |
| 5 | Linked PR merged and every acceptance item has evidence | `status:resolved` | Comment the `acceptance-evidence` block | Yes |
| 6 | Linked PR merged but acceptance evidence is incomplete or ambiguous | `status:needs-acceptance` | Comment the remaining/unchecked items; keep open | No |
| 7 | Duplicate or explicitly superseded, with a concrete superseding issue/PR | `status:resolved` + `duplicate` | Comment the evidence and reference | Yes |
| 8 | Blocked by another open issue | `status:blocked` | Comment `Blocked by #N` | No |
| 9 | No activity for 30+ days | `status:stale` | Comment the stale notice | No |
| 10 | Has `status:stale` and activity within 30 days | (remove `status:stale`) | Remove the stale label; no comment | No |
| 11 | None of the above | (none) | Leave unchanged | No |

Every issue must have one type label: `bug`, `docs`, `documentation`, `ci`,
`contracts`, `rules`, `benchmark`, `ledger`, `security`, `enhancement`,
`dependencies`, `github_actions`, or `accessibility`. Sprint 1 issues also need
one `prio:*`, one `size:*`, and `sprint-1`. If no type fits, report the gap
instead of inventing one.

Acceptance evidence must be deterministic enough to check:

```text
acceptance-evidence:
- [x] <acceptance item>: <command/check> -> <result>
- [ ] <remaining item>: <why it is not met>
```

If any box is unchecked or the evidence is ambiguous, keep the issue open.

## 6. Labels

Keep at most one `status:*` label; replace the previous one. A merged PR has no
status label; a resolved issue retains `status:resolved`.

| Label | Meaning |
|---|---|
| `status:in-progress` | Draft, actively edited, or linked to an open PR |
| `status:blocked` | Mechanical/CI/human block; details in the comment |
| `status:needs-triage` | No owner/priority/route yet |
| `status:needs-acceptance` | Linked merged PR; acceptance evidence pending |
| `status:tracking` | Epic/tracking issue; excluded from nightly |
| `status:stale` | In-progress without owner/PR for 7 days |
| `epic` / `tracking` | Multi-issue outcome or long-lived tracker |
| `agent:ready` / `agent:blocked` | Nightly routing state |
| `status:needs-review` | CI green; valid independent review record missing |
| `status:changes-requested` | Review found blocking findings |
| `status:ready-to-merge` | All gates pass; eligible for the configured merge |
| `status:needs-triage` | Missing type/priority/size; use `needs-acceptance` for acceptance gaps |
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

Issue security routing:

```text
<!-- triage:v1 state=blocked item=issue-<n> head=none -->
Please do not post vulnerability details publicly. Use the private reporting
process in SECURITY.md. This public issue will be handled by the maintainer.
```

Issue duplicate/superseded:

```text
<!-- triage:v1 state=resolved item=issue-<n> head=none -->
Closed as duplicate/superseded by #<issue-or-pr>: <specific evidence>. The
superseding item is the source of truth.
```

Issue in progress / blocked:

```text
<!-- triage:v1 state=in-progress item=issue-<n> head=none -->
Linked to open PR #<n>. Keep open until it merges and acceptance evidence is
recorded.
```

```text
<!-- triage:v1 state=blocked item=issue-<n> head=none -->
Blocked by #<n>: <reason>. Keep open until the dependency is resolved.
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
