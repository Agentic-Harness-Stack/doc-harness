from __future__ import annotations

from pathlib import Path

import pytest
from doc_harness.audit import audit, build_ledger
from doc_harness.audit.ledger import RULE_IDS, evaluate_ledger_rules
from doc_harness.contracts import Fact, FactLedger, Source, Span

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "ledger"

NUM_POS = [FIXTURES / f"num-{i:02d}.md" for i in range(1, 6)]
NUM_NEG = [FIXTURES / f"num-neg-{i:02d}.md" for i in range(1, 6)]
DATE_POS = [FIXTURES / "dates.md", *[FIXTURES / f"date-pos-{i:02d}.md" for i in range(1, 5)]]
DATE_NEG = [*[FIXTURES / f"date-{i:02d}.md" for i in range(1, 5)], FIXTURES / "date-neg-01.md"]
UNIT_POS = [FIXTURES / f"unit-pos-{i:02d}.md" for i in range(1, 6)]
UNIT_NEG = [FIXTURES / "units.md", *[FIXTURES / f"unit-{i:02d}.md" for i in range(1, 5)]]
NEG_POS = [FIXTURES / "negation.md", *[FIXTURES / f"neg-pos-{i:02d}.md" for i in range(1, 6)]]
NEG_NEG = [*[FIXTURES / f"neg-{i:02d}.md" for i in range(1, 5)], FIXTURES / "neg-neg-01.md"]
SRC_POS = [FIXTURES / "source.md", *[FIXTURES / f"src-pos-{i:02d}.md" for i in range(1, 5)]]
SRC_NEG = [*[FIXTURES / f"src-{i:02d}.md" for i in range(1, 5)], FIXTURES / "src-neg-01.md"]


def _span(text: str = "35%") -> Span:
    return Span(start=0, end=len(text), text=text, quote_hash="q", span_quality="degraded")


def _hits(path: Path, rule_id: str | None = None) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    hits = evaluate_ledger_rules(build_ledger(path), text=text)
    return [hit for hit in hits if rule_id is None or hit["rule_id"] == rule_id]


def _synthetic_fact(fact_id: str, span: Span, text: str = "35%") -> Fact:
    return Fact(
        fact_id=fact_id,
        type="percentage",
        text=text,
        normalized=text,
        span=span,
        source=Source(kind="none"),
    )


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


@pytest.mark.parametrize("path", NUM_POS)
def test_num_positives_are_p1_with_anchors(path: Path):
    hits = _hits(path, "DH-FACT-NUM-001")
    assert hits
    assert all(hit["severity"] == "P1" for hit in hits)
    assert all(hit["span"].text.strip() for hit in hits)
    assert all(hit["why"] and hit["fix"] and hit["evidence"] for hit in hits)


@pytest.mark.parametrize("path", NUM_NEG)
def test_num_negatives_are_clean(path: Path):
    assert _hits(path, "DH-FACT-NUM-001") == []


def test_num_flags_missing_baseline_even_with_source(tmp_path: Path):
    path = tmp_path / "baseline.md"
    path.write_text("来源：中国信通院报告，成本下降 18%。\n", encoding="utf-8")
    hits = _hits(path, "DH-FACT-NUM-001")
    assert [hit["severity"] for hit in hits] == ["P1"]
    assert "基线" in hits[0]["why"]


@pytest.mark.parametrize("path", DATE_POS)
def test_date_positives_are_p2(path: Path):
    hits = _hits(path, "DH-FACT-DATE-001")
    assert hits
    assert all(hit["severity"] == "P2" for hit in hits)
    assert all(hit["why"] and hit["fix"] and hit["span"].text.strip() for hit in hits)


@pytest.mark.parametrize("path", DATE_NEG)
def test_date_negatives_are_clean(path: Path):
    assert _hits(path, "DH-FACT-DATE-001") == []


@pytest.mark.parametrize(
    ("name", "severity"),
    [
        ("unit-pos-01.md", "P1"),
        ("unit-pos-02.md", "P1"),
        ("unit-pos-03.md", "P1"),
        ("unit-pos-04.md", "P1"),
        ("unit-pos-05.md", "P2"),
    ],
)
def test_unit_positives_detect_inconsistency(name: str, severity: str):
    hits = _hits(FIXTURES / name, "DH-FACT-UNIT-001")
    assert hits
    assert hits[0]["severity"] == severity
    assert hits[0]["span"].text.strip()
    assert len(hits[0]["evidence"]) >= 2


@pytest.mark.parametrize("path", UNIT_NEG)
def test_unit_negatives_are_clean(path: Path):
    assert _hits(path, "DH-FACT-UNIT-001") == []


def test_unit_synonyms_are_not_inconsistent(tmp_path: Path):
    path = tmp_path / "synonym.md"
    path.write_text("延迟为 120 ms。\n\n延迟为 120 毫秒。\n", encoding="utf-8")
    assert _hits(path, "DH-FACT-UNIT-001") == []


@pytest.mark.parametrize(
    ("name", "severity"),
    [
        ("negation.md", "P1"),
        ("neg-pos-01.md", "P1"),
        ("neg-pos-02.md", "P1"),
        ("neg-pos-03.md", "P1"),
        ("neg-pos-04.md", "P1"),
        ("neg-pos-05.md", "P2"),
    ],
)
def test_neg_positives_are_flagged(name: str, severity: str):
    hits = _hits(FIXTURES / name, "DH-FACT-NEG-001")
    assert hits
    assert severity in {hit["severity"] for hit in hits}
    assert all(hit["needs_human"] for hit in hits)


@pytest.mark.parametrize("path", NEG_NEG)
def test_neg_negatives_are_clean(path: Path):
    assert _hits(path, "DH-FACT-NEG-001") == []


@pytest.mark.parametrize("path", SRC_POS)
def test_src_positives_are_p1(path: Path):
    hits = _hits(path, "DH-FACT-SRC-001")
    assert hits
    assert all(hit["severity"] == "P1" for hit in hits)
    assert all(hit["needs_human"] and hit["span"].text.strip() for hit in hits)


@pytest.mark.parametrize("path", SRC_NEG)
def test_src_negatives_are_clean(path: Path):
    assert _hits(path, "DH-FACT-SRC-001") == []


def test_span_positives_are_p2():
    facts = [
        _synthetic_fact("F-empty", Span(start=0, end=3, text="", quote_hash="q")),
        _synthetic_fact("F-zero", Span(start=0, end=0, text="", quote_hash="q")),
        _synthetic_fact("F-no-hash", Span(start=0, end=3, text="35%", quote_hash="")),
        _synthetic_fact("F-mismatch", Span(start=0, end=3, text="36%", quote_hash="q")),
        _synthetic_fact("F-blank", Span(start=0, end=3, text="   ", quote_hash="q")),
    ]
    ledger = FactLedger(
        ledger_id="L-SPAN",
        created_at="2026-11-03T00:00:00Z",
        document={"path": "synthetic.md", "chars": 80},
        facts=facts,
        counts={"percentage": 5},
    )
    hits = [hit for hit in evaluate_ledger_rules(ledger, text="") if hit["rule_id"] == "DH-FACT-SPAN-001"]
    assert len(hits) == 5
    assert all(hit["severity"] == "P2" for hit in hits)
    assert all(hit["why"] and hit["fix"] and hit["evidence"] for hit in hits)


@pytest.mark.parametrize("path", NUM_POS)
def test_span_negatives_are_clean(path: Path):
    assert _hits(path, "DH-FACT-SPAN-001") == []


def test_each_family_has_five_positive_and_negative_cases():
    for group in (NUM_POS, NUM_NEG, DATE_POS, DATE_NEG, UNIT_POS, UNIT_NEG, NEG_POS, NEG_NEG, SRC_POS, SRC_NEG):
        assert len(group) >= 5
    assert len(NUM_POS) >= 5  # well-formed ledgers double as SPAN negatives


def test_rule_ids_are_stable_and_complete():
    assert set(RULE_IDS) == {
        "DH-FACT-NUM-001",
        "DH-FACT-DATE-001",
        "DH-FACT-UNIT-001",
        "DH-FACT-NEG-001",
        "DH-FACT-SRC-001",
        "DH-FACT-SPAN-001",
    }


def test_every_p1_has_span_and_evidence():
    for path in sorted(FIXTURES.glob("*.md")):
        for hit in _hits(path):
            if hit["severity"] == "P1":
                assert hit["span"].text.strip(), (path.name, hit["rule_id"])
                assert hit["evidence"], (path.name, hit["rule_id"])


def test_ledger_only_never_emits_p0():
    for path in sorted(FIXTURES.glob("*.md")):
        report = audit(path, ledger=True)
        fact_issues = [issue for issue in report["issues"] if issue["dimension"] == "fact_fidelity"]
        assert all(issue["severity"] in {"P1", "P2"} for issue in fact_issues)
        assert all(issue["rule_id"] in RULE_IDS for issue in fact_issues)
    assert audit(NUM_POS[0], ledger=True)["issues"]


def test_audit_ledger_wires_all_families():
    expected = {
        "num-01.md": "DH-FACT-NUM-001",
        "date-pos-01.md": "DH-FACT-DATE-001",
        "unit-pos-01.md": "DH-FACT-UNIT-001",
        "neg-pos-01.md": "DH-FACT-NEG-001",
        "src-pos-01.md": "DH-FACT-SRC-001",
    }
    for name, rule_id in expected.items():
        report = audit(FIXTURES / name, ledger=True)
        fact_issues = [issue for issue in report["issues"] if issue["dimension"] == "fact_fidelity"]
        assert any(issue["rule_id"] == rule_id for issue in fact_issues), name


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


def test_fixtures_cover_five_extraction_families():
    files = sorted(FIXTURES.glob("*.md"))
    assert len(files) >= 30
    types = []
    for path in files:
        types.extend(fact.type for fact in build_ledger(path).facts)
    for family in ("number", "date", "unit", "negation", "source"):
        assert types.count(family) >= 5, family


FACT_RULE_FIXTURES = Path(__file__).resolve().parent / "fixtures" / "rules"
FACT_RULE_IDS = [
    "DH-FACT-NUM-001",
    "DH-FACT-DATE-001",
    "DH-FACT-UNIT-001",
    "DH-FACT-NEG-001",
    "DH-FACT-SRC-001",
]


@pytest.mark.parametrize("rule_id", FACT_RULE_IDS)
def test_fact_rule_fixture_pairs_trigger(rule_id: str):
    stem = rule_id.lower()
    positive = FACT_RULE_FIXTURES / f"{stem}-pos.md"
    negative = FACT_RULE_FIXTURES / f"{stem}-neg.md"

    def hits(path: Path) -> set[str]:
        text = path.read_text(encoding="utf-8")
        return {hit["rule_id"] for hit in evaluate_ledger_rules(build_ledger(path), text=text)}

    assert rule_id in hits(positive)
    assert rule_id not in hits(negative)
