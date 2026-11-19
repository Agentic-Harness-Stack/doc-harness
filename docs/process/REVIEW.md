# Review Checklist

> **v8 supersession:** the unified approval, review-evidence, required-check and merge rules are in [UNIFIED-AGENT-WORKFLOW.md](UNIFIED-AGENT-WORKFLOW.md). Where this file conflicts, that file wins.

Reviewers write their findings independently before reading the author's summary.
Every finding cites a file path/line or a command output. Verdict:
`APPROVE` / `REQUEST_CHANGES` / `COMMENT`; an APPROVE must state what was **not**
reviewed.

## 0. Context

- [ ] Linked issue: `Closes #____`; scope matches the issue; no drive-by changes.
- [ ] PR title follows Conventional Commits; every commit has `Signed-off-by`.
- [ ] Changed lines <= 400, or `size:justified` with a split rationale.
- [ ] Base is current `main`; no new commits after review (new commits require re-review).

## 1. Correctness

- [ ] Reproduce with the PR commands; output matches the description.
- [ ] Boundaries: empty input, long document, repeated runs, error paths.
- [ ] Exit codes match 0/1/2/4/5; no hidden network or LLM calls.
- [ ] Determinism: same input, same normalized report.

## 2. Tests

- [ ] New tests were red before green (author provides failure output).
- [ ] Fixtures are minimal, synthetic, and contain no private data.
- [ ] At least one negative fixture (must not fire).
- [ ] Existing assertions were not deleted, skipped, or weakened.
- [ ] Error paths have tests.

## 3. Schema / contract

- [ ] Pydantic models are the source of truth; generated schema is not hand-edited.
- [ ] `uv run python scripts/export_schema.py && git diff --exit-code schema/` is clean.
- [ ] `extra="forbid"`, required/default values, and `schema_version` are correct.
- [ ] v1 changes are additive; breaking changes link to a `docs/rfcs/` RFC.
- [ ] Old reports remain readable; migration notes exist.

## 4. Rule ID / span

- [ ] ID matches `^[A-Z][A-Z0-9]{1,15}(-[A-Z0-9]{2,15})*-\d{3}$`.
- [ ] Metadata: dimension, default severity, docs URL, version.
- [ ] `0 <= start <= end <= len(text)`; `text[start:end]` matches the quoted evidence.
- [ ] P0 has evidence + span; otherwise it is downgraded.
- [ ] Rule is in the registry; no pattern text used as a rule ID.

## 5. False positives

- [ ] PR states when the rule must **not** fire.
- [ ] A negative fixture passes.
- [ ] Public smoke has no new false positives.
- [ ] AI-tell signals do not become P0 alone; dosage/co-occurrence/whitelist are used.
- [ ] Section-scope, tables, comments, and outline cases are considered.

## 6. Privacy / license

- [ ] Diff contains no customer names, internal paths, tokens, private docs, or meeting text.
- [ ] Fixtures are synthetic; `benchmark/private/` is not tracked.
- [ ] New dependencies/vendored code have license, NOTICE, and provenance.
- [ ] Public cases have `license` + `provenance`; `scripts/check_licenses.py` passes.
- [ ] Untrusted input (zip bomb/XXE/path traversal/prompt injection) is handled.

## 7. Benchmark delta

- [ ] Base/head SHA, command, and runtime are provided.
- [ ] All public cases show verdict/P0/P1/P2/L3 before and after.
- [ ] No cherry-picking; new failures are explained.
- [ ] Private seeds report aggregates only, not case details.
- [ ] Smoke results are not described as precision/recall.

## 8. Docs / API / release

- [ ] README, `docs/reference/`, and CLI help are in sync.
- [ ] Error messages are actionable; logs contain no sensitive data.
- [ ] CHANGELOG/version/migration updated when needed.
- [ ] Release gates: benchmark, license, sign-off, rollback plan.

## 9. Verdict

- [ ] No unresolved blocking comments.
- [ ] R2 PR: head-bound human approval + exact-head CI + `review-gate`; R2a also has an A7 report.
- [ ] Regular PR: exact-head CI + Kilo clean + `review-gate`; no human approval for R0/R1.
- [ ] Hard-protected PR: human merge after `review-gate`; truth documents may use the truth-integrator.
- [ ] Governance change: owner instruction + independent review + sign-off record; 7-day comment period unless explicitly waived.
- [ ] "Not reviewed" scope: ____________________.
- [ ] Verdict: APPROVE / REQUEST_CHANGES / COMMENT.

## Agent review record

`review-record: v1` is deprecated as merge evidence. The authoritative record is
the exact-head `review-gate` check-run, produced from Kilo's `kilo-verdict-v1`
output plus evidence and approvals. The template below is retained only for
historical PRs.

Post one `review-record: v1` on the exact head:

```text
review-record: v1
reviewer: <role/session>
reviewer_login: <github login>
reviewer_session: <session id>
reviewer_kind: agent | human
author: <github login>
author_session: <session id>
head_sha: <sha>
verdict: APPROVE | REQUEST_CHANGES | COMMENT
a6: PASS | FAIL
a7: PASS | FAIL
kilo_critical: <int>
kilo_warning: <int>
scope: <files reviewed>
not_reviewed: <exclusions>
evidence: <commands + outputs / report path>
blocking: <count and links>
```

Only `APPROVE` with `blocking: 0`, A6/A7 PASS, and Kilo C/W=0 authorizes merge.
The owner retains hold/veto and R2 policy sign-off; this record is not a human
approval.


