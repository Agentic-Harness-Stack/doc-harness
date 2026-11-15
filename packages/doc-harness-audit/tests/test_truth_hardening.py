"""Regression tests for the truth contract/CLI skeleton hardening fixes.

The skeleton has no implemented checks, so findings are constructed directly to
exercise verdict, policy, report-ID, and rendering behavior.
"""

from __future__ import annotations

import inspect
import json
from pathlib import Path

import pytest
from doc_harness.audit import build_claim_graph, build_fact_graph, cli
from doc_harness.audit.truth.report import (
    _report_id,
    _verdict,
    build_truth_report,
    render_truth_markdown,
    write_truth,
)
from doc_harness.contracts import (
    ClaimGrounding,
    DocumentInfo,
    Evidence,
    Span,
    TruthCoverageItem,
    TruthFinding,
    TruthPolicy,
    TruthReport,
    TruthVerdict,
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


def _finding(severity: str, *, spans: list[Span] | None = None) -> TruthFinding:
    if spans is None:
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


def test_verdict_blocks_on_p0_even_with_incomplete_coverage() -> None:
    coverage = _coverage("not_audited")
    findings = [_finding("P0")]
    verdict = _verdict(coverage, findings)
    assert verdict.status == "blocked"
    assert (verdict.p0, verdict.p1, verdict.p2) == (1, 0, 0)
    assert _verdict(findings, coverage).status == "blocked"


def test_verdict_is_not_audited_without_audited_coverage() -> None:
    verdict = _verdict(_coverage("not_audited", "skipped"), [_finding("P1")])
    assert verdict.status == "not_audited"
    assert (verdict.p0, verdict.p1, verdict.p2) == (0, 1, 0)


@pytest.mark.parametrize("status", ["not_audited", "skipped", "abstained"])
def test_verdict_reviews_on_incomplete_coverage(status: str) -> None:
    assert _verdict(_coverage("audited", status), []).status == "review"


@pytest.mark.parametrize("severity", ["P1", "P2"])
def test_verdict_reviews_on_findings(severity: str) -> None:
    assert _verdict(_coverage("audited"), [_finding(severity)]).status == "review"


def test_verdict_is_clean_with_full_coverage_and_no_findings() -> None:
    verdict = _verdict(_coverage("audited", "partial"), [])
    assert verdict.status == "clean"
    assert (verdict.p0, verdict.p1, verdict.p2) == (0, 0, 0)


def test_verdict_populates_severity_grounding_and_abstained_counters() -> None:
    findings = [_finding("P0"), _finding("P1"), _finding("P2")]
    grounding = [
        ClaimGrounding(claim_id="C-1", status="grounded", evidence_ids=["E-1"]),
        ClaimGrounding(claim_id="C-2", status="attributed"),
        ClaimGrounding(claim_id="C-3", status="unverified"),
        ClaimGrounding(claim_id="C-4", status="not_checked"),
        ClaimGrounding(claim_id="C-5", status="contradicted", fact_ids=["PF-1"]),
    ]
    verdict = _verdict(_coverage("audited", "abstained"), findings, grounding)
    assert verdict.status == "blocked"
    assert (verdict.p0, verdict.p1, verdict.p2) == (1, 1, 1)
    assert verdict.grounded == 1
    assert verdict.unverified == 3
    assert verdict.contradicted == 1
    assert verdict.abstained == 1


def test_truth_policy_rejects_non_truth_severity() -> None:
    with pytest.raises(ValidationError):
        TruthPolicy(fail_on=["info"])


def test_truth_policy_accepts_truth_severities() -> None:
    policy = TruthPolicy(fail_on=["P0", "P1", "P2"])
    assert policy.fail_on == ["P0", "P1", "P2"]


def test_p0_finding_rejects_two_identical_spans() -> None:
    duplicate = _span("120", 0)
    with pytest.raises(ValidationError):
        _finding("P0", spans=[duplicate, duplicate.model_copy()])


def test_p0_finding_accepts_two_distinct_exact_spans() -> None:
    finding = _finding("P0", spans=[_span("120", 0), _span("180", 10)])
    assert len(finding.spans) == 2
    assert {span.span_quality for span in finding.spans} == {"exact"}
    assert len({(span.block_id, span.start, span.end) for span in finding.spans}) == 2


@pytest.mark.parametrize("status", ["grounded", "contradicted"])
def test_claim_grounding_support_status_requires_ids(status: str) -> None:
    with pytest.raises(ValidationError):
        ClaimGrounding(claim_id="C-1", status=status)


@pytest.mark.parametrize("status", ["grounded", "contradicted"])
def test_claim_grounding_support_status_accepts_fact_or_evidence_ids(status: str) -> None:
    assert ClaimGrounding(claim_id="C-1", status=status, fact_ids=["PF-1"]).fact_ids == ["PF-1"]
    assert ClaimGrounding(claim_id="C-2", status=status, evidence_ids=["E-1"]).evidence_ids == ["E-1"]


def test_report_id_is_stable_for_identical_inputs() -> None:
    coverage = _coverage("partial")
    grounding = [ClaimGrounding(claim_id="C-1", status="not_checked")]
    first = _report_id("sha", TruthPolicy(), [], coverage, grounding)
    second = _report_id("sha", TruthPolicy(), [], coverage, grounding)
    assert first == second
    assert first.startswith("TR-")


def test_report_id_changes_with_policy() -> None:
    coverage = _coverage("partial")
    grounding = [ClaimGrounding(claim_id="C-1", status="not_checked")]
    base = _report_id("sha", TruthPolicy(), [], coverage, grounding)
    assert _report_id("sha", TruthPolicy(as_of="2026-11-15"), [], coverage, grounding) != base
    assert _report_id("sha", TruthPolicy(fail_on=["P1"]), [], coverage, grounding) != base


def test_report_id_changes_with_findings() -> None:
    coverage = _coverage("partial")
    grounding = [ClaimGrounding(claim_id="C-1", status="not_checked")]
    base = _report_id("sha", TruthPolicy(), [], coverage, grounding)
    assert _report_id("sha", TruthPolicy(), [_finding("P2")], coverage, grounding) != base


def test_report_id_changes_with_coverage() -> None:
    grounding = [ClaimGrounding(claim_id="C-1", status="not_checked")]
    base = _report_id("sha", TruthPolicy(), [], _coverage("partial"), grounding)
    assert _report_id("sha", TruthPolicy(), [], _coverage("audited"), grounding) != base


def test_report_id_changes_with_grounding() -> None:
    coverage = _coverage("partial")
    base = _report_id("sha", TruthPolicy(), [], coverage, [ClaimGrounding(claim_id="C-1", status="not_checked")])
    grounded = [ClaimGrounding(claim_id="C-1", status="grounded", fact_ids=["PF-1"])]
    assert _report_id("sha", TruthPolicy(), [], coverage, grounded) != base


def test_report_id_tracks_mode_and_candidate_sha256_when_supported() -> None:
    """The skeleton helper has no mode/candidate inputs; the stacked checks branch adds them."""
    parameters = inspect.signature(_report_id).parameters
    if "mode" not in parameters or "candidate_sha256" not in parameters:
        pytest.skip("skeleton _report_id has no mode/candidate_sha256 inputs")
    coverage = _coverage("partial")
    grounding = [ClaimGrounding(claim_id="C-1", status="not_checked")]
    base = _report_id("sha", TruthPolicy(), [], coverage, grounding)
    assert _report_id("sha", TruthPolicy(), [], coverage, grounding, mode="rewrite") != base
    assert _report_id("sha", TruthPolicy(), [], coverage, grounding, candidate_sha256="candidate") != base


def test_build_truth_report_id_is_stable_and_policy_sensitive(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 性能\n\nP95 延迟为 120 ms。\n")
    first = build_truth_report(source)
    second = build_truth_report(source)
    third = build_truth_report(source, policy=TruthPolicy(as_of="2026-11-15"))
    assert first.report_id == second.report_id
    assert third.report_id != first.report_id
    assert first.verdict.status == "not_audited"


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


def test_write_truth_validates_dict_before_writing(tmp_path: Path) -> None:
    out_json = tmp_path / "truth.json"
    out_md = tmp_path / "truth.md"
    with pytest.raises(ValidationError):
        write_truth({"report_id": "TR-1"}, out_json=out_json, out_md=out_md)
    assert not out_json.exists()
    assert not out_md.exists()


def test_markdown_collapses_newlines_and_escapes_pipes_in_scope() -> None:
    report = TruthReport(
        report_id="TR-1",
        created_at="2026-01-01T00:00:00+00:00",
        document=DocumentInfo(path="doc.md"),
        policy=TruthPolicy(),
        verdict=TruthVerdict(status="review"),
        coverage=[TruthCoverageItem(check_id="T1", status="partial", scope="line1\nline2|x")],
        limitations=["not external fact verification"],
    )
    rendered = render_truth_markdown(report)
    assert "| T1 | partial | line1 line2\\|x |" in rendered
    assert "line1\nline2" not in rendered


def test_cli_review_truth_includes_truth_and_returns_zero(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 方案\n\n建议在现有机房建设边缘平台。\n")
    out = tmp_path / "review.json"
    code = cli.main(["review", str(source), "--truth", "--json", str(out)])
    assert code == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert {"audit", "facts", "claims", "truth"} <= set(payload)
    assert payload["truth"]["verdict"]["status"] == "not_audited"
    assert payload["truth"]["claim_grounding"]
    assert all(item["status"] == "not_audited" for item in payload["truth"]["coverage"])


def test_cli_review_rejects_output_over_source(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 性能\n\nP95 延迟为 120 ms。\n")
    assert cli.main(["review", str(source), "--json", str(source)]) == 2


def test_cli_truth_json_defaults_to_exit_zero_and_not_audited(tmp_path: Path) -> None:
    source = _write(tmp_path / "doc.md", "# 性能\n\nP95 延迟为 120 ms。\n")
    out = tmp_path / "truth.json"
    assert cli.main(["truth", str(source), "--json", str(out)]) == 0
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["verdict"]["status"] == "not_audited"
    assert report["findings"] == []
    assert all(item["status"] == "not_audited" for item in report["coverage"])


def test_cli_truth_fail_on_p1_stays_zero_in_skeleton(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The skeleton emits no findings, so --fail-on P1 cannot fire yet; exit 0 is expected."""
    source = _write(tmp_path / "doc.md", "# 性能\n\nP95 延迟为 120 ms。\n")
    assert cli.main(["truth", str(source), "--fail-on", "P1"]) == 0
    assert json.loads(capsys.readouterr().out)["verdict"]["status"] == "not_audited"
