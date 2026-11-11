# Branch protection

## Current status

`main` is protected by the active repository ruleset **`main-protection`**
(id `26587270`). The legacy branch-protection API is not used; a 404 from that
endpoint does not mean protection is absent.

Current rules:

- target: `refs/heads/main`
- pull request required; **0 approving reviews** (agent review gate, policy v7)
- required checks: **`CI gate`**, then **`review-gate`** after #132 lands
- `Kilo Code Review` is advisory (it does not run on dependency-bot PRs)
- strict required checks (branch must be up to date)
- linear history; no merge commits
- no force-push; no deletion
- no bypass actors
- repository merge methods: **rebase only** (`squash=false`, `merge=false`)
- branch auto-deletion on merge

`commit-lint` is live under `CI gate` (#116). `review-gate` is pending #108
wiring; add it to the required list when its workflow is green on a real PR.
Until then the QM applies the review-record check manually.

## Multi-member policy

- No per-PR human approval is required. See `MERGE-GUARDIAN.md` policy v7.
- Every merge needs an independent agent review record on the exact head.
- R2 changes (contracts, schema, `.github/`, process, release/license/security)
  need an independent review with A6/A7 evidence and an owner policy sign-off.
- CODEOWNERS names teams for notification and ownership; it is **not** used as a
  human approval gate (`require_code_owner_review=false`).
- The owner retains `hold`/veto; this is not a per-PR approval.

## Target settings

When the repository plan supports them, keep the ruleset as the source of truth
and add:

- required checks: `CI gate` (includes `commit-lint`), `Kilo Code Review`; add `review-gate` when #108 wiring lands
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
