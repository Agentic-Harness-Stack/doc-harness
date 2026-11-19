# Branch protection

> **v8 supersession:** the unified approval, review-evidence, required-check and merge rules are in [UNIFIED-AGENT-WORKFLOW.md](UNIFIED-AGENT-WORKFLOW.md). Where this file conflicts, that file wins.

## Current status

`main` is protected by the active repository ruleset **`main-protection`**
(id `26587270`). The legacy branch-protection API is not used; a 404 from that
endpoint does not mean protection is absent.

Current rules:

- target: `refs/heads/main`
- pull request required; **0 approving reviews** (agent review gate, policy v7)
- required checks: **`CI gate`**, **`review-gate`** (live; ruleset `26587270`; #132)
- `Kilo Code Review` is advisory (it does not run on dependency-bot PRs)
- strict required checks (branch must be up to date)
- linear history; no merge commits
- no force-push; no deletion
- no bypass actors
- repository merge methods: **rebase only** (`squash=false`, `merge=false`)
- branch auto-deletion on merge

`commit-lint` is live under `CI gate` (#116). `review-gate` is live (#132,
`369cb4a`) and is a required ruleset check; the QM posts the `review-record: v1`
on the exact head. Only the trusted login `ralf003` is accepted
(`scripts/review_gate.py:26`); a record from another login does not satisfy the
check.

## Multi-member policy

- No per-PR human approval is required. See `MERGE-GUARDIAN.md` policy v7.
- Every merge needs an independent agent review record on the exact head.
- R2 changes (contracts, schema, `.github/`, process, release/license/security)
  need an independent review with A6/A7 evidence and an owner policy sign-off.
- CODEOWNERS names teams for notification and ownership; it is **not** used as a
  human approval gate (`require_code_owner_review=false`).
- The owner retains `hold`/veto; this is not a per-PR approval.

## Target settings

Keep the ruleset as the source of truth (already live: `CI gate` + `review-gate`
required; `Kilo Code Review` advisory) and extend it with:
- conversation resolution
- merge queue, once the team wants it
- Actions pinned by SHA

Do not enable `require_code_owner_review` unless the team deliberately wants a
CODEOWNERS approval in addition to the agent review gate.

## Ruleset update procedure

Use the GitHub API/ruleset UI, not branch-protection commands:

```text
GET  /repos/{owner}/{repo}/rulesets
GET  /repos/{owner}/{repo}/rulesets/26587270
PATCH /repos/{owner}/{repo}/rulesets/26587270
```

Change the repository merge methods and the ruleset `allowed_merge_methods` in
the same change. If the team switches to squash, update this file,
`MERGE-GUARDIAN.md`, `PR-ISSUE-SOP.md`, and the QM in one PR/sign-off.

Break-glass: disable only the affected rule for a failed CI/infra incident;
record the incident, owner, expiry, and re-enable the same day. Never use an
admin merge or bypass for normal work.
