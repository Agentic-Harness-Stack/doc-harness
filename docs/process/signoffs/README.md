# Sign-off records

High-risk changes require an owner policy sign-off record (S1+ unless the policy-v7 exception applies). Create one file per decision:

```text
YYYY-MM-DD-<slug>.md
```

## Trust levels (D4)

| Level | Mechanism | What it proves |
|---|---|---|
| S0 | local JSON/Markdown record | intent only; not tamper-evident |
| S1 | signed Git commit (SSH/GPG) | key holder approved this head |
| S2 | OIDC/SSO identity bound to the run | named identity approved |
| S3 | append-only enterprise audit trail | org-grade evidence |

High-risk L3/schema/security/release/license changes require **S1 or stronger**. S0 is a working
record, not proof; do not describe it as human sign-off without the trust level.

**Operating-model exception (policy v7):** an owner instruction that changes the
agent review gate itself may be recorded as S0 with the explicit note
`policy-v7-owner-instruction`. Product, release, license, and security decisions
still require S1 or stronger.

Minimum fields:

- Decision / change
- PR or issue link
- Base SHA and Head SHA
- Author
- Signer / role
- Trust level: S0 / S1 / S2 / S3
- Signature / identity reference
- Independence statement (not the author, no shared session, no conflict)
- Decision: approve / reject / abstain
- Time (UTC)
- Evidence / rationale
- Dissent (if any)
- Scope of sign-off
- Expiry / follow-up (if any)
- New commits after Head SHA invalidate the sign-off until re-signed, except an
  administrative signoff commit that only adds/updates the record; it must state
  `signed_head_sha` and that no substantive change is present.

A PR comment is an index, not a substitute for this record.
