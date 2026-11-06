# Sign-off: quality-manager

- Date (UTC): 2026-11-06
- Decision / change: Adopt Quality Manager policy v2 (replaces Merge Guardian v1):
  authors auto-open PRs; QM runs A6 `qa-verifier` + A7 `code-reviewer` on the
  exact head SHA and merges regular PRs; the human is out of the nightly loop
  except for high-risk/governance sign-offs.
- PR or issue: `docs/qm-policy-v2` (this branch/PR)
- Base SHA: `6feca10`
- Head SHA: branch head at merge (this file is part of the change)
- Author: automation setup (agent), on Owner instruction
- Signer / role: Owner (`ralf003`), repository maintainer
- Independence: QM is a separate role from the author; A6/A7 are independent
  read-only subagents; the human sign-off is reserved for high-risk items.
- Decision: approve
- Scope of sign-off: routine PR authoring, review, and merge automation; high-risk
  and governance PRs remain manual.
- Evidence / rationale:
  - `main-protection` ruleset (id `26587270`) active: PR + `CI gate` + linear
    history + no force-push/deletion.
  - Authors create PRs via API; QM cron requires CI green, ≤400 lines, non-
    governance paths, A6 PASS, A7 PASS, and a SHA-pinned squash merge.
  - QM cron `wku_1b0fa6e58001avEjP0DvpoSSVR`; audit log `%TEMP%\kilo\dh-quality`.
- Deviation: `WORKING-AGREEMENTS.md` §4.1's 7-day comment period for required-
  check/governance changes is waived by the Owner for this operational policy;
  the two-human rule remains deferred under the solo-maintainer clause.
- Dissent: none recorded.
- Expiry / follow-up: review after 7 days (2026-11-13); pause immediately on a
  wrong merge.
- Rollback: disable ruleset `26587270`, set `allow_auto_merge=false`, delete the
  QM cron, and revert this record.
- If new commits land after Head SHA, this sign-off is invalid until re-signed.
