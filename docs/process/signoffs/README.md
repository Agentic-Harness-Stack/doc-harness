# Sign-off records

High-risk changes require a human sign-off record. Create one file per decision:

```text
YYYY-MM-DD-<slug>.md
```

Minimum fields:

- Decision / change
- PR or issue link
- Base SHA and Head SHA
- Author
- Signer / role
- Independence statement (not the author, no shared session, no conflict)
- Decision: approve / reject / abstain
- Time (UTC)
- Evidence / rationale
- Dissent (if any)
- Scope of sign-off
- Expiry / follow-up (if any)
- New commits after Head SHA invalidate the sign-off until re-signed.

A PR comment is an index, not a substitute for this record.
