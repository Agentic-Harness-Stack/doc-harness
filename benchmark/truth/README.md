# Truth pilot

A 10-case reproducibility pilot for the deterministic truth report:

- 5 signal cases: T1 numeric conflict (metric and quarter scope), T2 reversed
  range, T2 share over 100%, T3 invalid date.
- 5 clean controls: different metrics, valid range, growth rate, valid date,
  target-vs-actual.

Results: [RESULTS.md](RESULTS.md).

Run:

```bash
uv run python benchmark/truth/run.py
uv run python benchmark/truth/run.py --json
```

The pilot checks expected `check_id`/`rule_id` sets and the verdict. Every case
currently expects `review`, because T5/T7 are not audited and T8 is incomplete;
this is deliberate honesty, not a pass/fail benchmark score.

This is not the public 30/300-case benchmark. It is a small, synthetic,
deterministic smoke suite that catches regressions in the implemented checks. No
LLM, network, or private data is used.
