# Branch protection

## Current status

The repository is private on a GitHub free plan. Branch protection and repository
rulesets are unavailable (API returns 403: "Upgrade to GitHub Pro or make this
repository public"). CI is therefore advisory at the GitHub level until the plan
changes.

## Merge discipline while protection is unavailable

- `main` changes only through a PR.
- Merge only when CI is green, an independent review record exists, and all blocking
  comments are resolved.
- No admin bypass.
- Squash merge only; delete the branch after merge.
- High-risk PRs require the human sign-off rules in `WORKING-AGREEMENTS.md`.

## Target settings (apply when available)

Required:

- Require a pull request before merging.
- Require status checks to pass.
- Require branches to be up to date.
- Require conversation resolution.
- Require linear history.
- Block force pushes.
- Block deletions.
- Do not allow bypassing the above settings (including admins).
- Require at least 1 approval (raise to 2 when a second human maintainer exists).
- Require code owner review once CODEOWNERS has more than one human owner.

Required checks (once CI is split into jobs):

```text
lint
type
test (3.11)
test (3.12)
test (3.13)
schema-drift
benchmark-smoke
build
wheel-smoke
pr-title
dco
privacy
license
pr-size
rule-meta
review-gate
```

## `gh api` commands

Replace placeholders before running. These require GitHub Pro/Team or a public repo.

```bash
gh api -X PUT repos/Agentic-Harness-Stack/doc-harness/branches/main/protection \
  -H "Accept: application/vnd.github+json" \
  -F required_status_checks.strict=true \
  -F required_status_checks.contexts[]='lint' \
  -F required_status_checks.contexts[]='type' \
  -F required_status_checks.contexts[]='test (3.11)' \
  -F required_status_checks.contexts[]='test (3.12)' \
  -F required_status_checks.contexts[]='test (3.13)' \
  -F required_status_checks.contexts[]='schema-drift' \
  -F required_status_checks.contexts[]='benchmark-smoke' \
  -F required_status_checks.contexts[]='build' \
  -F required_status_checks.contexts[]='wheel-smoke' \
  -F enforce_admins=true \
  -F required_pull_request_reviews.dismiss_stale_reviews=true \
  -F required_pull_request_reviews.required_approving_review_count=1 \
  -F restrictions=null \
  -F allow_force_pushes=false \
  -F allow_deletions=false \
  -F required_conversation_resolution=true \
  -F required_linear_history=true
```

Rulesets alternative:

```bash
gh api -X POST repos/Agentic-Harness-Stack/doc-harness/rulesets \
  -H "Accept: application/vnd.github+json" \
  --input docs/process/branch-ruleset.json
```

Keep the JSON ruleset in this directory when it is ready.

## Manual UI

Settings -> Branches -> Add branch protection rule -> `main`; enable the settings
above. Take a screenshot and link it in the Sprint 1 issue.
