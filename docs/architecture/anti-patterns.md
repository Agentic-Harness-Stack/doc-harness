# Anti-patterns and hard constraints

These are the failure modes that make a document-audit project look like a toy.

| # | Anti-pattern | Hard constraint |
|---:|---|---|
| 1 | Word list = AI detector | AI-tell signals cannot trigger P0 alone; require dosage + co-occurrence + genre whitelist. v0.1 scanner computes raw/suppressed/effective internally; the report exposes effective only; v0.2 adds the counts |
| 2 | "Sounds human" as the goal | No humanizer positioning; metrics are facts, arguments, reader task, over-editing |
| 3 | LLM judge as truth | P0 needs deterministic evidence + human arbitration; judge calibrated (κ≥0.6); audit and judge use different model families |
| 4 | Decorative schema | Contract tests: every P0 has evidence/span; no constant confidence; mode behavior matrix |
| 5 | One-click rewrite | Proposal-first; L1 explicit `--apply-safe --yes` with backup/rollback; L2/L3 signed apply; diff + facts-to-preserve; over-editing rate ≤5% before release |
| 6 | Genre if/else | Versioned profile registry; engine contains no genre literals; profile tests |
| 7 | Demo benchmark | 30 dev / 300 frozen test; match rule/span/action; pre-registered metrics |
| 8 | P0 inflation / P2 noise | P0 needs observable criteria + evidence; P2 grouped and ranked; false-positive budget per document |
| 9 | Broken parse/span | Original-document coordinate system + block_id + quote_hash; table/comment fixtures; no silent 60-item truncation |
| 10 | Sign-off theater / self-review | Audit/rewrite separation; sign-off records role/decision/time/dissent; no L2/L3 application without sign-off; L1 only via explicit `--apply-safe --yes` with backup/rollback |

## v0.1 guardrails already in place

- Audit and rewrite are separate; the CLI does not overwrite by default. Only an
  explicit L1 apply or a signed L2/L3 apply writes (D12).
- L3 carries steelman + sign-off requirement.
- AI-tell issues are P2; roadmap issues are P0.
- Private documents are excluded from the public benchmark; synthetic example is
  committed.
- Vendored rules are Apache-2.0 with a recorded NOTICE; public artifacts are
  checked for copyleft dependency markers.
