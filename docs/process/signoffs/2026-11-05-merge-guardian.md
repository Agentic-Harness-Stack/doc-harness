# Sign-off: merge-guardian

- Date (UTC): 2026-11-05
- Decision / change: Adopt Merge Guardian policy v1, the `main-protection`
  branch ruleset, and repository auto-merge for regular PRs.
- PR or issue: `docs/merge-guardian-policy` (this branch/PR)
- Base SHA: `0514e24`
- Head SHA: branch head at merge (this file is part of the change)
- Author: automation setup (agent), on Owner instruction
- Signer / role: Owner (`ralf003`), repository maintainer
- Independence: Owner is the maintainer; the independent review for regular PRs
  is the Kilo Code Review record plus green CI; agent review is not human
  sign-off.
- Decision: approve
- Scope of sign-off: merge automation for regular PRs only; high-risk and
  governance PRs remain manual (see `docs/process/MERGE-GUARDIAN.md`).
- Evidence / rationale:
  - Ruleset `main-protection` (id `26587270`): active, targets
    `refs/heads/main`, requires PR, `CI gate`, linear history, blocks force
    pushes and deletions.
  - `allow_auto_merge=true`, squash-only, delete branch on merge.
  - Guardian cron requires a clean Kilo review, full CI, non-governance paths,
    <=400 lines, and a SHA-pinned squash merge.
- Deviation: `WORKING-AGREEMENTS.md` §4.1 asks for a 7-day comment period for
  required-check/governance changes. The Owner instructed immediate adoption on
  2026-11-05 and waives that waiting period for this change; the two-human rule
  remains deferred under the solo-maintainer clause.
- Dissent: none recorded.
- Expiry / follow-up: review the policy and merge audit after 7 days
  (2026-11-12); pause immediately if a wrong merge is detected.
- Rollback: disable ruleset `26587270`, set `allow_auto_merge=false`, delete the
  guardian cron task, and revert this record.
- If new commits land after Head SHA, this sign-off is invalid until re-signed.
