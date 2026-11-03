from __future__ import annotations

from pathlib import Path

import pytest
from doc_harness.audit import audit, build_ledger
from doc_harness.audit.ledger import evaluate_ledger_rules
from doc_harness.contracts import Fact, FactLedger, Source, Span

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "ledger"
NUM_FIXTURES = [FIXTURES / f"num-{i:02d}.md" for i in range(1, 6)]


def _span(text: str = "35%") -> Span:
    return Span(start=0, end=len(text), text=text, quote_hash="q", span_quality="degraded")


def test_fact_ledger_contract_roundtrip():
    fact = Fact(
        fact_id="F-1",
        type="percentage",
        text="35%",
        normalized="35%",
        span=_span(),
        source=Source(kind="none"),
        protected=True,
        note="",
    )
    ledger = FactLedger(
        ledger_id="L-1",
        created_at="2026-11-03T00:00:00Z",
        document={"path": "sample.md", "chars": 4},
        facts=[fact],
        counts={"percentage": 1},
        limitations=["not a truth check"],
    )
    data = ledger.to_dict()
    assert data["facts"][0]["fact_id"] == "F-1"
    assert FactLedger.from_dict(data).facts[0].normalized == "35%"


@pytest.mark.parametrize(
    ("name", "expected_type", "expected_text"),
    [
        ("num-01.md", "percentage", "35%"),
        ("num-02.md", "number", "1200 请求/秒"),
        ("num-03.md", "percentage", "18%"),
        ("num-04.md", "percentage", "99.95%"),
        ("num-05.md", "number", "300 万元"),
        ("dates.md", "date", "近期"),
        ("units.md", "unit", "请求/秒"),
        ("negation.md", "negation", "并非不重要"),
        ("source.md", "source", "https://example.com/report"),
    ],
)
def test_fixtures_extract_expected_mentions(name: str, expected_type: str, expected_text: str):
    ledger = build_ledger(FIXTURES / name)
    assert any(fact.type == expected_type and fact.text == expected_text for fact in ledger.facts)
    for fact in ledger.facts:
        assert ledger.document.sha256
        assert fact.span.end >= fact.span.start
        assert fact.span.text == fact.text


def test_ledger_fixture_coverage_and_zero_fabrication():
    files = sorted(FIXTURES.glob("*.md"))
    assert len(files) >= 30
    for path in files:
        ledger = build_ledger(path)
        assert ledger.facts, path.name
        assert sum(ledger.counts.values()) == len(ledger.facts)
        for fact in ledger.facts:
            assert fact.fact_id.startswith("F-")
            assert fact.span.text == fact.text


def test_fact_ids_are_stable_across_runs():
    first = build_ledger(FIXTURES / "units.md")
    second = build_ledger(FIXTURES / "units.md")
    assert [f.fact_id for f in first.facts] == [f.fact_id for f in second.facts]


def test_five_unsourced_numbers_are_p1():
    hits = []
    for path in NUM_FIXTURES:
        hits.extend(evaluate_ledger_rules(build_ledger(path)))
    assert len(hits) >= 5
    assert {hit["rule_id"] for hit in hits} == {"DH-FACT-NUM-001"}
    assert {hit["severity"] for hit in hits} == {"P1"}
    assert all(hit["span"].text for hit in hits)


def test_ledger_only_never_emits_p0():
    for path in sorted(FIXTURES.glob("*.md")):
        report = audit(path, ledger=True)
        fact_issues = [issue for issue in report["issues"] if issue["dimension"] == "fact_fidelity"]
        assert all(issue["severity"] in {"P1", "P2"} for issue in fact_issues)
        assert all(issue["rule_id"] == "DH-FACT-NUM-001" for issue in fact_issues)
    assert audit(NUM_FIXTURES[0], ledger=True)["issues"]


def test_audit_ledger_marks_fact_fidelity_partial():
    report = audit(FIXTURES / "num-01.md", ledger=True)
    dimension = next(item for item in report["dimensions"] if item["id"] == "fact_fidelity")
    coverage = next(item for item in report["coverage"]["items"] if item["dimension"] == "fact_fidelity")
    assert dimension["status"] == "partial"
    assert coverage["status"] == "partial"
    assert "ledger-lite" in coverage["scope"]
    assert any("ledger-lite" in item for item in report["limitations"])


def test_cli_ledger_writes_json_and_markdown(tmp_path):
    import json

    from doc_harness.audit.cli import main

    out_json = tmp_path / "ledger.json"
    out_md = tmp_path / "ledger.md"
    code = main(["ledger", str(FIXTURES / "num-01.md"), "--json", str(out_json), "--markdown", str(out_md)])
    assert code == 0
    assert json.loads(out_json.read_text(encoding="utf-8"))["counts"]["percentage"] == 1
    assert "事实账本" in out_md.read_text(encoding="utf-8")


def test_thirty_fixtures_cover_five_families():
    files = sorted(FIXTURES.glob("*.md"))
    assert len(files) >= 30
    types = []
    for path in files:
        types.extend(fact.type for fact in build_ledger(path).facts)
    for family in ("number", "date", "unit", "negation", "source"):
        assert types.count(family) >= 5, family
