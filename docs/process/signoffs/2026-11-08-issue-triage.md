# Sign-off: durable issue triage timer

- Date (UTC): 2026-11-08
- Decision / change: Add a repository-owned scheduled/event issue triage workflow
  with claim TTL, stale detection, acceptance routing, and epic/tracking
  exclusion. No per-PR human approval is introduced.
- PR or issue: issue #119
- Base SHA: `240fafa` (origin/main at branch start)
- Head SHA: `de83b64dba12a8d46a163194ce6c21fa1d12aef8`
- Signed head SHA: `de83b64dba12a8d46a163194ce6c21fa1d12aef8`
- Administrative signoff commit: this commit only adds/updates this signoff
  record; it contains no substantive change.
- Author: automation setup (agent), on Owner instruction
- Trust level: S0 (`policy-v7-owner-instruction`; policy-v7 exception)
- Signature / identity reference: none (S0 local record; GitHub `@ralf003`)
- Signer / role: Owner (`@ralf003`), repository maintainer
- Independence: agent-authored implementation; owner instruction is the policy
  authorization under v7.
- Decision: approve
- Scope: `.github/workflows/issue-triage.yml`, `scripts/triage_issues.py`,
  `tests/test_issue_triage.py`, and `docs/process/ISSUE-TRIAGE.md`.
- Evidence / rationale:
  - dry-run against the live repository produced idempotent plans;
  - label cleanup: #86/#89 `epic`, #57 `tracking`, #98 `status:in-progress`,
    #101/#107 `status:needs-acceptance`, #108 `status:blocked`, #119 triaged;
  - `pytest tests/test_issue_triage.py` and full local gates pass.
- Deviation: no 7-day comment period; owner requested implementation now.
- Follow-up: #108 review-gate/commit-lint remains separate.
- Review retry: 2026-11-08 (administrative record only; no substantive change)
- Rollback: disable/delete `.github/workflows/issue-triage.yml`; labels are
  reversible and the script never closes issues or edits source.
