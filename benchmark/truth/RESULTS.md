# Truth pilot results

- Date: 2026-11-16
- Commit: `31bfa22` (plus this results file)
- Command: `uv run python benchmark/truth/run.py`
- Result: **10/10 ok**
- Environment: Linux, Python 3.11; deterministic; no network or LLM.

| Case | Type | Expected | Actual | Status |
|---|---|---|---|---|
| `t1-p95-conflict` | signal | T1 / `DH-FACT-NUM-002` | T1 / `DH-FACT-NUM-002` | review |
| `t1-quarter-conflict` | signal | T1 / `DH-FACT-NUM-002` | T1 / `DH-FACT-NUM-002` | review |
| `t2-range-reversed` | signal | T2 / `DH-FACT-RANGE-001` | T2 / `DH-FACT-RANGE-001` | review |
| `t2-share-over-100` | signal | T2 / `DH-FACT-PCT-001` | T2 / `DH-FACT-PCT-001` | review |
| `t3-invalid-date` | signal | T3 / `DH-FACT-DATE-002` | T3 / `DH-FACT-DATE-002` | review |
| `clean-different-metrics` | control | none | none | review |
| `clean-valid-range` | control | none | none | review |
| `clean-growth-percent` | control | none | none | review |
| `clean-valid-date` | control | none | none | review |
| `clean-target-vs-actual` | control | none | none | review |

Every case reports `review`, because T5/T7 are `not_audited` and T8 is incomplete.
This is deliberate honesty: no findings is not a pass, and `clean` requires all
checks audited.

## What this does and does not show

- It shows the implemented T1/T2/T3 checks are reproducible and quiet on five
  clean controls.
- It does **not** show precision/recall, production accuracy, or “best in class”.
- It is not the 30/300-case public benchmark. Cases are synthetic and small.
- It does not cover T4/T6 (stacked #161), T5/T7, or T8 (stacked #155).

## Reproduce

```bash
uv run python benchmark/truth/run.py
uv run python benchmark/truth/run.py --json
```
