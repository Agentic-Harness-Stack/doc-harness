# 2026-11-19 Unified agent workflow v8

- Requested by: owner (approved in the Kilo session on 2026-11-19)
- Author: automation setup (agent), on owner instruction
- Decision / change: replace policy v7 merge approval with the unified
  Kilo-first, exact-head `review-gate` model:
  - R0/R1: `CI gate` + Kilo clean + `review-gate`; deterministic guardian merges.
  - R2: head-bound human approval; R2a also A7; hard-protected paths human-merged.
  - Labels and `review-record: v1` are no longer merge evidence.
  - `review-gate` validates Kilo's exact-head `kilo-verdict-v1` JSON and evidence.
  - `main` no longer requires branches to be up-to-date; post-merge verification
    runs in the guardian workflow. A merge queue is the future strict option.
- Independence: Kilo is external; A6/A7 escalation identities are allowlisted in
  `.github/reviewers.yml`; R2 human approval is head-bound and separate.
- Risks: Kilo output format must be canaried before `review-gate` becomes
  required; fork check creation must be canaried; Actions versions are verified
  before pinning.
- Rollback: disable guardian `--apply`, restore the previous ruleset JSON, revert
  this policy/workflow PR, and record an incident in `GOVERNANCE.md`/process log.
- Evidence: `.github/workflows/ci.yml`, `review-gate.yml`, `guardian.yml`,
  `scripts/{review_gate,guardian,evidence_check,agent_gate_common}.py`,
  `tests/test_agent_gate.py`, `docs/process/UNIFIED-AGENT-WORKFLOW.md`,
  `BRANCH-PROTECTION.md`, `MERGE-GUARDIAN.md`, `REVIEW.md`.
- Not a human signature where law or a release contract requires one.
