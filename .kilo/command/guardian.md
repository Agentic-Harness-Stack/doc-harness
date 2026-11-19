---
description: Run the Doc-Harness guardian (deterministic checks + CAS merge).
agent: repo-guardian
---
Run the Doc-Harness guardian for: $ARGUMENTS

1. `git fetch origin --prune`.
2. Run `python scripts/guardian.py --check` (or `--pr <N>`).
3. Read the exact-head `CI gate` and `review-gate` checks, the Kilo verdict,
   evidence and R2 approval yourself.
4. Use `A6`/`A7` only for R2a, Kilo CRITICAL/WARNING, or owner request.
5. Apply with `python scripts/guardian.py --apply --pr <N>` only when the checks
   are green. Hard-protected paths and truth documents are never auto-merged.
6. Confirm the merge SHA and post-merge result; open the `main-broken` incident
   if main verification fails.
