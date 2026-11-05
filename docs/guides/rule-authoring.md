# Rule authoring guide

Goal: add one deterministic rule in about 30 minutes with positive and negative
fixtures, a false-positive note, and a benchmark delta or no-change baseline.

Related: [rule registry](../reference/rules.md) · [fact ledger](../reference/ledger.md) · [review](../process/REVIEW.md) · [data policy](../process/DATA-POLICY.md).

## Before you start

Read the [registry catalog](../reference/rules.md#catalog-39-active-rules) and
search for an existing rule that already covers the defect. State the defect and
false-positive boundary in one sentence each: a rule must answer a reviewer
question, not just match a word.

Fixtures are synthetic: never use a customer document, internal path, meeting text,
personal name, or real metric (see [data policy](../process/DATA-POLICY.md)); never change the schema in a rule PR.

## 30-minute checklist

| Minute | Step | Output |
| ---: | --- | --- |
| 0–5 | Scope, dimension, category, ID | One-sentence defect and false-positive boundary |
| 5–10 | Positive and negative fixtures | Two minimal Markdown files |
| 10–15 | Registry entry | Valid rule object and docs anchor |
| 15–25 | Detector and test | Code path, rule registration, regression test |
| 25–30 | Benchmark and PR evidence | Before/after result or explicit no-change baseline |

## 1. Choose the dimension and ID

| Dimension | Use for | ID prefix |
| --- | --- | --- |
| `fact_fidelity` | Numbers, dates, units, negation, sources, spans | `DH-FACT-*` |
| `argument` | Claims, evidence, roadmap executability | `DH-ARG-*` |
| `genre` | Document type, required elements | `DH-GEN-*` |
| `ai_tells` | Lexical, syntactic, structural, meta, translationese signals | `DH-AI-*` |

Choose `CAT` from an existing family (`NUM`, `DATE`, `UNIT`, `NEG`, `SRC`,
`SPAN`, `SYN`, `LEX`, `STRUCT`, `META`, `TRANS`, `ROAD`, `OUTLINE`, `REQ`) and
the next free `NNN`. Never reuse a retired ID:

```bash
uv run python - <<'PY'
from doc_harness.audit.rules.registry import load_registry
r = load_registry()
print(sorted(x for x in r.rules if x.startswith("DH-FACT-SRC-")), sorted(r.retired))
PY
```

P0 only for a blocking decision/delivery defect; it needs a span and evidence,
and AI-tell signals cannot be P0 alone. P1 is fix-before-external-use. P2 is a
diagnostic that needs human judgment.

## 2. Write the fixtures

Ledger rules use `packages/doc-harness-audit/tests/fixtures/ledger/`; scanner
rules use `packages/doc-harness-audit/tests/fixtures/rules/`. A fact rule may
also keep a canonical positive/negative pair under `fixtures/rules/` when it is
covered by the registry trigger test; the ledger corpus remains under
`fixtures/ledger/`. Example pair for `DH-FACT-SRC-002` ("source label has no
report title/version"):

```markdown
<!-- .../fixtures/ledger/src-title-pos-01.md -->
# 来源测试
来源：中国信通院，成本下降 18%。
```

```markdown
<!-- .../fixtures/ledger/src-title-neg-01.md -->
# 来源测试
来源：中国信通院《2025 年算力报告》，成本下降 18%。
```

Keep the positive fixture minimal. The negative fixture must look close to the
positive one but differ in the specific suppressing condition. Record expected
span text, start/end, severity, and rule ID in the test. Do not rely on context
outside the fixture, and do not include a real person, customer, URL, ticket, or
metric.

## 3. Add the registry entry

Add one object to the `rules` array in
`packages/doc-harness-audit/src/doc_harness/audit/rules/registry.json`:

```json
{
  "id": "DH-FACT-SRC-002",
  "name": "来源缺少报告标题或版本",
  "dimension": "fact_fidelity",
  "layer": "L2",
  "severity": "P2",
  "status": "active",
  "version": "1.0.0",
  "requires_llm": false,
  "fixtures": {
    "positive": ["packages/doc-harness-audit/tests/fixtures/ledger/src-title-pos-01.md"],
    "negative": ["packages/doc-harness-audit/tests/fixtures/ledger/src-title-neg-01.md"]
  },
  "false_positive_note": "内部材料可能只允许机构名；无法公开定位时应标注待核实，而不是要求虚构标题。",
  "docs_url": "docs/reference/rules.md#dh-fact-src-002"
}
```

Add the anchor to [rules.md](../reference/rules.md) under the correct dimension:

```markdown
#### DH-FACT-SRC-002
来源缺少报告标题或版本 · L2 · P2
```

`check_rules.py` verifies fixture paths and a non-empty false-positive note. It
does not verify the rendered docs anchor; check that in the link pass.

## 4. Implement the detector

### Track A: map an existing scanner pattern

If the vendored scanner already emits a pattern or word-list category with no
stable ID, add it to `legacy_patterns`:

```json
"legacy_patterns": { "existing_pattern_name": "DH-AI-LEX-007" }
```

Add the rule object, both fixtures, and the docs anchor. The parametrized
`test_rule_fixtures_exist_and_scan_rules_trigger` asserts the ID appears on the
positive fixture and not the negative one. Use this path only when detection
already exists; keep the old key as a legacy alias.

### Track B: add a deterministic ledger rule

Ledger rules live in
`packages/doc-harness-audit/src/doc_harness/audit/ledger/rules.py`. A rule is a
function `(ledger, text) -> list[dict]` that calls `_finding(...)` with a stable
ID, severity, why, fix, and evidence, and is added to `_RULES`.

```python
def _rule_src_title(ledger: FactLedger, text: str) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for fact in ledger.facts:
        if fact.type != "source" or fact.source.kind not in {"document", "attribution"}:
            continue
        locator = fact.source.locator.strip()
        if not locator or _locator_is_vague(locator):
            continue
        if re.search(r"《[^》]+》|\b(?:19|20)\d{2}\b|v\d", locator):
            continue
        findings.append(
            _finding(
                "DH-FACT-SRC-002",
                "P2",
                fact,
                "来源只有机构或泛称，没有报告标题、版本或年份，读者无法定位到具体材料。",
                "补充报告名（可用《》）、版本或年份；无法公开定位时标注“待核实”。",
                title="来源缺少报告标题或版本",
                needs_human=True,
            )
        )
    return findings


_RULES = (  # existing rules...
    ("DH-FACT-SRC-002", _rule_src_title),
)
```

Never invent a source or fact to make a finding look specific. A P1 finding must
have a non-empty span; degrade to P2 rather than emit P1 without an anchor.
Ledger-only findings are P1/P2 candidates for review, not truth verdicts. Respect
context suppression, and keep the rule deterministic and offline unless
`requires_llm` is explicitly `true` and the PR documents the opt-in path.

## 5. Add the regression test

For a ledger rule, add a focused test in
`packages/doc-harness-audit/tests/test_ledger.py`:

```python
def test_src_title_positive_and_negative():
    hits = _hits(FIXTURES / "src-title-pos-01.md", "DH-FACT-SRC-002")
    assert hits and hits[0]["severity"] == "P2" and hits[0]["span"].text.strip()
    assert not _hits(FIXTURES / "src-title-neg-01.md", "DH-FACT-SRC-002")
```

For a scanner rule, the registry test covers trigger/no-trigger. Add an
engine-level test only when effective severity, dedupe, suppression, or report
mapping changes. Run the narrow checks, then the full gate:

```bash
uv run python scripts/check_rules.py
uv run pytest packages/doc-harness-audit/tests/test_registry.py \
  packages/doc-harness-audit/tests/test_ledger.py -q
make check
```

## 6. Record the benchmark delta

On the base and head commits:

```bash
uv run python benchmark/run.py --split public --format jsonl > /tmp/bench-base.jsonl
uv run python benchmark/run.py --split public --format jsonl > /tmp/bench-head.jsonl
```

Report base/head SHA, exact command, runtime, per-case verdict and issue counts
before/after, and every new failure with an explanation. Private seeds report
aggregates only, never case details.

If the rule cannot affect any public case, state an explicit
**no-public-case-change baseline**: same command, base/head SHA, and identical
public results. Do not describe the smoke/pilot suite as precision or recall, and
do not claim a quality improvement from it.

## 7. Docs and PR checklist

- [ ] Stable ID; no retired ID reuse.
- [ ] Positive and negative fixtures, synthetic only.
- [ ] Expected span, severity, and rule ID asserted.
- [ ] Non-empty false-positive note.
- [ ] Docs anchor exists at `docs/reference/rules.md#<lowercase-id>`.
- [ ] `scripts/check_privacy.py` passes.
- [ ] Benchmark delta or explicit no-public-case-change baseline.
- [ ] `make check-ci` passes locally.
- [ ] One issue, one concern; commit has `Signed-off-by` (`git commit -s`).
- [ ] No schema change in a rule PR.
