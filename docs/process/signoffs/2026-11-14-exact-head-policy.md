# Sign-off: exact-head review policy

- Date (UTC): 2026-11-14
- Decision / change: Remove the rebase-refresh, administrative-signoff, and
  Kilo-warning waiver exceptions. Every reviewed head is exact; any new commit
  requires a new `review-record: v1`. Commit signoff records before the final
  review.
- PR or issue: #134
- Base SHA: `dd78f8045a6bdf985658f6ebdbd5bc523ee2ec4a`
- Author: automation setup (agent), on Owner instruction
- Trust level: S0 (`policy-v7-owner-instruction`)
- Signer / role: Owner (`@ralf003`), repository maintainer
- Independence: agent-authored; owner instruction; not a per-PR human approval.
- Decision: approve
- Scope: review-record validation and process documentation; no product code.
- Evidence: `scripts/check_review_record.py` already enforces exact head and
  C/W/blocking zero; this record removes the conflicting prose.
- Rollback: restore the previous prose and the documented exceptions.
