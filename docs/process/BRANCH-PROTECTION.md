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
- Squash merge only; do not delete branches manually. Rely on GitHub
  auto-deletion or a maintainer.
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
- Require 0 approvals while solo; 1 after a second human maintainer has write access; 2 for high-risk changes.
- Require code owner review once CODEOWNERS has more than one human owner.

Required check: **`CI gate`** (stable aggregation check). Granular jobs feed it;
do not require every matrix job name directly, because renaming a job would
silently break protection.

Current granular jobs:

```text
pr-title
dco
privacy
pr-size
test (3.11)
test (3.12)
test (3.13)
CI gate
```

Planned granular jobs: `quality`, `dependency-audit`, `secret-scan`,
`benchmark-smoke`, `build`, `wheel-smoke`, `docs`, `coverage`.

## Approvals while solo

GitHub does not allow self-approval. While the project has one human maintainer,
set `required_approving_review_count=0`; require PR, status checks, conversation
resolution, linear history, no force-push, no deletion. Use the independent review
record + `CI gate` as the review evidence. Raise to 1 approval after a second human
maintainer has write access; raise to 2 for high-risk changes.

## `gh api` commands

Do not apply until #9 (CI hardening) is complete and the checks have been observed
on a real PR. These commands require GitHub Pro/Team or a public repo.

```bash
OWNER=Agentic-Harness-Stack
REPO=doc-harness

gh api --method PUT "repos/$OWNER/$REPO/branches/main/protection" \
  -H "Accept: application/vnd.github+json" \
  -F 'required_status_checks[strict]=true' \
  -F 'required_status_checks[contexts][]=CI gate' \
  -F 'enforce_admins=true' \
  -F 'required_pull_request_reviews[dismiss_stale_reviews]=true' \
  -F 'required_pull_request_reviews[require_code_owner_reviews]=false' \
  -F 'required_pull_request_reviews[required_approving_review_count]=0' \
  -F 'allow_force_pushes=false' \
  -F 'allow_deletions=false' \
  -F 'required_conversation_resolution=true' \
  -F 'required_linear_history=true'
```

If the API rejects `0`, use a ruleset with `required_approving_review_count: 0`
(GitHub Pro/Team/public) or add a second human reviewer. Never set 1 and self-approve.

Break-glass: temporarily disable protection only for a failed CI/infra incident;
record the incident, approver, expiry, and re-enable in the same day.

## Manual UI

Settings -> Branches -> Add branch protection rule -> `main`; enable the settings
above. Take a screenshot and link it in the Sprint 1 issue.
