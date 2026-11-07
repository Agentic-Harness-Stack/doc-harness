# Sign-off: quality-manager-v3

- Date (UTC): 2026-11-07
- Decision / change: Adopt Quality Manager policy v3:
  - **Kilo Code Review CRITICAL and WARNING are a hard merge gate**; the latest
    review must refer to the current head and show 0 CRITICAL / 0 WARNING
    (SUGGESTIONs may remain).
  - Size: ≤400 lines, or ≤800 with the `size:justified` label (matches the
    repository pr-size rule).
  - Merge requires Kilo gate + A6 `qa-verifier` PASS + A7 `code-reviewer` PASS
    (no P0/P1).
- PR or issue: `docs/qm-policy-v3` (this branch/PR)
- Base SHA: `03a95b9`
- Head SHA: branch head at merge (this file is part of the change)
- Author: automation setup (agent), on Owner instruction
- Signer / role: Owner (`ralf003`), repository maintainer
- Independence: QM is separate from the author; Kilo review, A6, and A7 are
  independent signals; the human sign-off is reserved for high-risk items.
- Decision: approve
- Scope of sign-off: routine authoring, review, and merge automation.
- Evidence / rationale:
  - `main-protection` ruleset (id `26587270`) active.
  - QM cron `wku_1b3b7c0f2001csKdmLEsOh0vRt`; nightly cron
    `wku_1b3b804040014hBYW1RXhUqcG4`.
  - Example: PR #90 (`feat/87a-fact-normalization`) has 2 CRITICAL / 7 WARNING
    from Kilo; under v3 it is blocked until those are cleared.
- Deviation: `WORKING-AGREEMENTS.md` §4.1's 7-day comment period for
  required-check/governance changes is waived by the Owner for this operational
  policy; the two-human rule remains deferred under the solo-maintainer clause.
- Dissent: none recorded.
- Expiry / follow-up: review after 7 days (2026-11-14); pause immediately on a
  wrong merge or a stale-review merge.
- Rollback: disable ruleset `26587270`, set `allow_auto_merge=false`, delete the
  QM cron, revert this record.
- If new commits land after Head SHA, this sign-off is invalid until re-signed.
