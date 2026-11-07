# Sign-off: operating model v7 (agent review gate)

- Date (UTC): 2026-11-07
- Decision / change: Adopt operating model v7: no per-PR human approval;
  independent agent review record + exact-head CI is the merge gate; owner keeps
  hold/veto and R2 policy sign-off. Replace QM v1/v2/v5/v6 drift with one
  canonical `MERGE-GUARDIAN.md` policy.
- PR or issue: issue #107; branch `docs/107-process-alignment`
- Base SHA: `e8d0b48c2e3012bb2faefc29ef92b52375c283cc`
- Head SHA: `8b5870e475dbe6a136cdd4fd44f1943466a01c21`
- Signed head SHA: `8b5870e475dbe6a136cdd4fd44f1943466a01c21`
- Administrative signoff commit: this commit only adds this signoff record; it contains no substantive change and keeps the signoff for `8b5870e475dbe6a136cdd4fd44f1943466a01c21`.
- Author: automation setup (agent), on Owner instruction
- Trust level: S0 (`policy-v7-owner-instruction`; README operating-model exception)
- Signature / identity reference: none (S0 local record; GitHub `@ralf003` identity)
- Signer / role: Owner (`@ralf003`), repository maintainer
- Independence: the review record is produced by a different agent session;
  this is not a human approval. The owner instruction records the policy choice.
- Decision: approve
- Scope: review/approval, merge method, branch protection documentation, QM
  policy, CODEOWNERS ownership, and risk tiers. It does not change product code.
- Evidence / rationale:
  - Active ruleset `main-protection` (id `26587270`): PR, strict `CI gate` +
    `Kilo Code Review`, 0 approvals, linear history, no force-push/deletion.
  - Repository merge methods: rebase only (`squash=false`, `merge=false`).
  - Maintainers team: `@jokemanfire`, `@ralf003`; writers include `@zyw02`.
  - Owner does not require a human approval per PR; the review record and CI
    carry the approval evidence.
- Deviation: the 7-day comment period for governance changes is waived by the
  Owner for this alignment. The two-human approval rule is retired in favor of
  two independent agent reviews for R2 changes; the owner retains veto.
- Follow-up: #108 adds the automated `review-gate` and `commit-lint` checks and
  enables them in the ruleset.
- Dissent: none recorded.
- Expiry / follow-up: review after 7 days (2026-11-14); pause QM on a wrong merge.
- Rollback: restore policy v2/v6 text, pause QM, and revert the ruleset/merge
  method in the same change. Never force-push `main`.
- If new commits land after Head SHA, this sign-off is invalid until re-signed.
