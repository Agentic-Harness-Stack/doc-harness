# Diff benchmark (synthetic pairs)

Ten small source/rewrite pairs for the protected-fact drift path. Five are
**clean** (wording/structure-only rewrites; no protected fact changes) and five
are **mutated** (exactly one protected fact changed). The set is synthetic
Chinese technical text with no PII.

- `manifest.json`: case list with `expected` (`clean`/`drift`) and, for mutated
  cases, `expected_finding`.
- `cases/case-01-source.md` ... `case-10-rewrite.md`: the pair contents.
- Repo-root `tests/test_diff_pairs.py`: manifest-driven regression test.

## Mutation coverage

| Case | Protected fact | Change | Expected finding |
|---|---|---|---|
| 01–05 | none | wording/structure only | `clean`, no hard drift |
| 06 | percentage | `20%` -> `25%` | `fact_lost`, P0 |
| 07 | date | gray-release start `2026-04-10` -> `2026-05-10` (full release unchanged) | `fact_lost`, P0 |
| 08 | unit | `14 天` -> `14 周` | `unit_mismatch`, P0 |
| 09 | negation | `不支持在线查询` -> `支持在线查询` | `fact_lost`, P0 |
| 10 | roadmap dependency marker | dependency removed | `roadmap_marker_lost`, P1 |

## Run

```bash
uv run pytest tests/test_diff_pairs.py -q
```

The test loads the manifest, runs the diff path on each pair, and asserts:
clean pairs have zero hard drift; mutated pairs report the expected hard-drift
finding.

## Add a case

1. Add `cases/case-NN-source.md` and `cases/case-NN-rewrite.md`.
2. Add a manifest entry. Clean pairs must keep every protected fact identical;
   mutated pairs must change exactly one protected fact and record the expected
   finding.
3. Run the test; a mutation that the diff does not catch is a real gap, not a
   test to loosen.

## Limits

- Synthetic and small: this is regression coverage, not a quality or
  precision/recall claim.
- It is not the 30-case dev benchmark or the 300-case frozen test.
- No PII, no confidential documents; do not add private material here.
