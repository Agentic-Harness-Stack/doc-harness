from __future__ import annotations

import json
from pathlib import Path

import pytest
from doc_harness.audit import build_claim_graph, build_fact_graph, cli
from doc_harness.audit.truth.report import _report_id, _verdict, build_truth_report, render_truth_markdown, write_truth
from doc_harness.contracts import (
    ClaimGrounding,
    Evidence,
    Span,
    TruthCoverageItem,
    TruthFinding,
    TruthPolicy,
)
from pydantic import ValidationError

_CHECK_IDS = ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8"]


def _write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def _span(text: str = "120", start: int = 0, *, block_id: str = "b1", quote_hash: str = "q1") -> Span:
    return Span(
        start=start,
        end=start + len(text),
        text=text,
        block_id=block_id,
        block_offset_start=0,
        block_offset_end=len(text),
        quote_hash=quote_hash,
        span_quality="exact" if block_id else "degraded",
    )


def _finding(severity: str) -> TruthFinding:
    spans = [_span("120", 0), _span("180", 10)] if severity == "P0" else [_span()]
    evidence = [Evidence(type="fact", ref="PF-1", text="120")] if severity in {"P0", "P1"} else []
    return TruthFinding(
        finding_id=f"TF-{severity}",
        rule_id="DH-FACT-NUM-002",
        check_id="T1",
        severity=severity,
        relation="contradicts",
        title="t",
        why="w",
        fix="f",
        spans=spans,
        evidence=evidence,
    )


def _coverage(*statuses: str) -> list[TruthCoverageItem]:
    return [TruthCoverageItem(check_id=_CHECK_IDS[index], status=status) for index, status in enumerate(statuses)]


def test_verdict_is_not_audited_without_audited_coverage() -> None:
    verdict = _verdict(_coverage("not_audited", "skipped"), [_finding("P1")])
    assert verdict.status == "not_audited"
    assert (verdict.p0, verdict.p1, verdict.p2) == (0, 1, 0)


def test_verdict_blocks_on_p0_even_before_coverage() -> None:
    verdict = _verdict(_coverage("not_audited"), [_finding("P0")])
    assert verdict.status == "blocked"
    assert (verdict.p0, verdict.p1, verdict.p2) == (1, 0, 0)
    assert _verdict([_finding("P0")], _coverage("not_audited")).status == "blocked"


def test_verdict_reviews_on_incomplete_coverage_or_findings() -> None:
    assert _verdict(_coverage("audited", "not_audited"), []).status == "review"
    assert _verdict(_coverage("audited", "skipped"), []).status == "review"
    assert _verdict(_coverage("audited", "abstained"), []).status == "review"
    assert _verdict(_coverage("audited"), [_finding("P1")]).status == "review"
    assert _verdict(_coverage("audited"), [_finding("P2")]).status == "review"


def test_verdict_clean_requires_full_coverage_and_zero_findings() -> None:
    verdict = _verdict(_coverage("audited", "partial"), [])
    assert verdict.status == "clean"
    assert (verdict.p0, verdict.p1, verdict.p2) == (0, 0, 0)


def test_verdict_populates_grounding_and_abstained_counters() -> None:
    grounding = [
        ClaimGrounding(claim_id="C-1", status="grounded", evidence_ids=["E-1"]),
        ClaimGrounding(claim_id="C-2", status="attributed"),
        ClaimGrounding(claim_id="C-3", status="contradicted", fact_ids=["PF-1"]),
        ClaimGrounding(claim_id="C-4", status="not_checked"),
    ]
    verdict = _verdict(_coverage("audited", "abstained"), [], grounding)
    assert verdict.status == "review"
    assert verdict.grounded == 1
    assert verdict.unverified == 2
    assert verdict.contradicted == 1
    assert verdict.abstained == 1


def test_report_id_tracks_policy_findings_and_grounding() -> None:
    coverage = _coverage("partial")
    grounding = [ClaimGrounding(claim_id="C-1", status="not_checked")]
    base = _report_id("sha", TruthPolicy(), [], coverage, grounding)
    assert _report_id("sha", TruthPolicy(), [], coverage, grounding) == base
    assert _report_id("sha", TruthPolicy(as_of="2026-11-15"), [], coverage, grounding) != base
    assert _report_id("sha", TruthPolicy(), [_finding("P2")], coverage, grounding) != base
    grounded = [ClaimGrounding(claim_id="C-1", status="grounded", fact_ids=["PF-1"])]
    assert _report_id("sha", TruthPolicy(), [], coverage, grounded) != base


def test_build_truth_report_id_is_stable_and_policy_sensitive(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 性能\n\nP95 延迟为 120 ms。\n")
    first = build_truth_report(source)
    second = build_truth_report(source)
    third = build_truth_report(source, policy=TruthPolicy(as_of="2026-11-15"))
    assert first.report_id == second.report_id
    assert third.report_id != first.report_id


def test_build_truth_report_reuses_supplied_graphs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = _write(tmp_path / "doc.md", "# 性能\n\nP95 延迟为 120 ms。\n")
    facts = build_fact_graph(source)
    claims = build_claim_graph(source, fact_graph=facts)

    def fail_extract(*args: object, **kwargs: object) -> None:
        raise AssertionError("extract must not run when both graphs are supplied")

    monkeypatch.setattr("doc_harness.audit.truth.report.extract", fail_extract)
    report = build_truth_report(source, fact_graph=facts, claim_graph=claims)
    assert report.document.sha256 == facts.document.sha256
    assert [item.claim_id for item in report.claim_grounding] == [claim.claim_id for claim in claims.claims]


def test_markdown_escapes_table_newlines_and_pipes(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 性能\n\nP95 延迟为 120 ms。\n")
    report = build_truth_report(source)
    coverage = [report.coverage[0].model_copy(update={"reason": "line1\nline2|x"}), *report.coverage[1:]]
    rendered = render_truth_markdown(report.model_copy(update={"coverage": coverage}))
    assert "line1 line2\\|x" in rendered
    assert "line1\nline2" not in rendered


def test_write_truth_validates_before_writing(tmp_path: Path) -> None:
    out_json = tmp_path / "truth.json"
    out_md = tmp_path / "truth.md"
    with pytest.raises(ValidationError):
        write_truth({"report_id": "TR-1"}, out_json=out_json, out_md=out_md)
    assert not out_json.exists()
    assert not out_md.exists()


def test_cli_truth_read_only_default_exit_zero(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 性能\n\nP95 延迟为 120 ms。\n")
    out = tmp_path / "truth.json"
    code = cli.main(["truth", str(source), "--json", str(out)])
    assert code == 0
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["verdict"]["status"] == "not_audited"
    assert report["findings"] == []
    assert all(item["status"] == "not_audited" for item in report["coverage"])
    assert source.read_text(encoding="utf-8").count("120") == 1


def test_cli_truth_fail_on_is_opt_in(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 性能\n\nP95 延迟为 120 ms。\n")
    assert cli.main(["truth", str(source), "--fail-on", "P1"]) == 0


def test_cli_truth_markdown(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 方案\n\n建议在现有机房建设边缘平台。\n")
    markdown = tmp_path / "truth.md"
    assert cli.main(["truth", str(source), "--markdown", str(markdown)]) == 0
    text = markdown.read_text(encoding="utf-8")
    assert "Truth report: NOT_AUDITED" in text
    assert "T8" in text
    assert "not external fact verification" in text


def test_cli_review_can_include_truth(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 方案\n\n建议在现有机房建设边缘平台。\n")
    out = tmp_path / "review.json"
    code = cli.main(["review", str(source), "--truth", "--json", str(out)])
    assert code == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert "audit" in payload and "facts" in payload and "claims" in payload
    assert payload["truth"]["schema_version"] == "1.0.0"
    assert payload["truth"]["verdict"]["status"] == "not_audited"
    assert payload["truth"]["claim_grounding"]
    assert all(item["status"] == "not_audited" for item in payload["truth"]["coverage"])


def test_cli_review_truth_failure_maps_to_review_failed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    source = _write(tmp_path / "doc.md", "# 方案\n\n建议在现有机房建设边缘平台。\n")

    def fail_build(*args: object, **kwargs: object) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(cli, "build_truth_report", fail_build)
    assert cli.main(["review", str(source), "--truth"]) == 4
    assert "E_REVIEW_FAILED" in capsys.readouterr().err


def test_cli_review_rejects_output_over_source(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 性能\n\nP95 延迟为 120 ms。\n")
    assert cli.main(["review", str(source), "--json", str(source)]) == 2


def test_cli_truth_rejects_output_over_source(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 性能\n\nP95 延迟为 120 ms。\n")
    assert cli.main(["truth", str(source), "--json", str(source)]) == 2
