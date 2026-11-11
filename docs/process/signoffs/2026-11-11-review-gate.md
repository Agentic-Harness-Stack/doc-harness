# Sign-off: review-gate and Kilo advisory

- Date (UTC): 2026-11-11
- Decision / change: Add the `review-gate` check, make Kilo advisory in the
  ruleset, and exempt dependency-bot PRs from Kilo while keeping `CI gate`.
- PR or issue: #132 / #108, #131
- Base SHA: `8f49674cdf9cb0939f443c42cf645d469619bd16`
- Head SHA: `9b0fca78a2bd99436b9a85b065d3258f006fecb9` (substantive head before this record)
- Signed head SHA: `9b0fca78a2bd99436b9a85b065d3258f006fecb9`
- Administrative signoff commit: this commit only adds this record; no
  substantive change.
- Author: automation setup (agent), on Owner instruction
- Trust level: S0 (`policy-v7-owner-instruction`)
- Signer / role: Owner (`@ralf003`), repository maintainer
- Independence: agent-authored; owner instruction; not a per-PR human approval.
- Decision: approve
- Scope: review-gate workflow/script, CI/docs policy, dependency-bot exemption.
- Evidence: script tests; review-record validator; no human approval added.
- Rollback: remove `review-gate` from ruleset and revert the workflow.
