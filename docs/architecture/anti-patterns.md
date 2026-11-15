# Anti-patterns and hard constraints

These are the failure modes that make a document-audit project look like a toy.

| # | Anti-pattern | Hard constraint |
|---:|---|---|
| 1 | Word list = AI detector | AI-tell signals cannot trigger P0 alone; require dosage + co-occurrence + genre whitelist. v0.1 scanner computes raw/suppressed/effective internally; the report exposes effective only; v0.2 adds the counts |
| 2 | "Sounds human" as the goal | No humanizer positioning; Humanizer-zh is a reference, not a product model (ADR-0011); metrics are facts, arguments, reader task, over-editing |
| 3 | LLM judge as truth | P0 needs deterministic evidence + human arbitration; judge calibrated (κ≥0.6); audit and judge use different model families |
| 4 | Decorative schema | Contract tests: every P0 has evidence/span; no constant confidence; mode behavior matrix |
| 5 | One-click rewrite | Command-level defaults (D12): `review`/`check` audit only; `rewrite` returns a proposal/redline; `fix` returns a complete revised copy + diff + change summary + fact-drift with the original unchanged; `diff` is read-only; only explicit `fix --in-place` writes after confirmation + backup, with L2/L3 signed apply; over-editing rate ≤5% before release |
| 6 | Genre if/else | Versioned profile registry; engine contains no genre literals; profile tests |
| 7 | Demo benchmark | 30 dev / 300 frozen test; match rule/span/action; pre-registered metrics |
| 8 | P0 inflation / P2 noise | P0 needs observable criteria + evidence; P2 grouped and ranked; false-positive budget per document |
| 9 | Broken parse/span | Original-document coordinate system + block_id + quote_hash; table/comment fixtures; no silent 60-item truncation |
| 10 | Sign-off theater / self-review | Audit/rewrite separation; sign-off records role/decision/time/dissent; no L2/L3 application without sign-off; only explicit `fix --in-place` writes after confirmation + backup |
| 11 | Ambiguous rewrite default | One command per intent: `review`/`check` audit only; `rewrite` proposal/redline; `fix` complete revised copy; `diff` read-only; only `fix --in-place` writes. Do not collapse these into one global rewrite default |

## v0.1 guardrails already in place

- Audit and rewrite are separate. `review`, CI `check`, `rewrite`, `fix`, and
  `diff` never write the source; only explicit `fix --in-place` writes, after
  confirmation + backup and with L2/L3 sign-off (D12).
- L3 carries steelman + sign-off requirement.
- AI-tell issues are P2; roadmap issues are P0.
- Private documents are excluded from the public benchmark; synthetic example is
  committed.
- Vendored rules are Apache-2.0 with a recorded NOTICE; public artifacts are
  checked for copyleft dependency markers.
