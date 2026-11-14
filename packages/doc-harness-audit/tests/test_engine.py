from __future__ import annotations

import json
from pathlib import Path

import pytest
from doc_harness.audit import audit, write_report
from doc_harness.audit import cli as cli_module
from doc_harness.audit.cli import _exit_code, main
from doc_harness.audit.config import AuditConfig
from doc_harness.audit.engine import _dimension_status, _sha256, _title
from doc_harness.audit.ingest import extract
from doc_harness.audit.ingest.formats import ReadOnlyFormatError, UnsupportedFormatError
from doc_harness.audit.rules import analyze
from doc_harness.contracts import validate_report

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
SAMPLE = ROOT / "examples/quickstart/sample.md"


def test_audit_sample_is_schema_valid_and_actionable():
    report = audit(SAMPLE, genre="proposal", audience=["技术负责人"], purpose="decide")
    validate_report(report)
    assert report["verdict"]["status"] == "fail"
    assert report["verdict"]["l3_required"] is True
    assert report["l3_proposals"][0]["action"] == "restructure"
    assert any(i["severity"] == "P0" for i in report["issues"])
    assert report["document"]["sha256"] == _sha256(extract(SAMPLE)[0])


def test_audit_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        audit(ROOT / "does-not-exist.md")


def test_outline_fixture_requires_human():
    report = audit(FIXTURES / "outline.md", genre="proposal")
    assert report["verdict"]["status"] == "needs_human"
    assert any(q["id"] == "Q-OUTLINE" for q in report["needs_human"])


def test_clean_proposal_has_no_roadmap_l3():
    report = audit(FIXTURES / "clean-proposal.md", genre="proposal")
    assert not any(i["rule_id"] == "DH-ARG-ROAD-001" for i in report["issues"])
    assert report["l3_proposals"] == []


def test_write_report_json_and_markdown(tmp_path: Path):
    report = audit(SAMPLE, genre="proposal")
    out_json = tmp_path / "report.json"
    out_md = tmp_path / "report.md"
    write_report(report, out_json=out_json, out_md=out_md)
    assert json.loads(out_json.read_text(encoding="utf-8"))["report_id"] == report["report_id"]
    markdown = out_md.read_text(encoding="utf-8")
    assert "## 维度" in markdown
    assert "L3 提案" in markdown


def test_extract_markdown_and_txt(tmp_path: Path):
    text, blocks = extract(SAMPLE)
    assert "边缘推理平台选型建议" in text
    assert any(b["type"] == "heading" for b in blocks)

    txt = tmp_path / "note.txt"
    txt.write_text("第一段。\n\n第二段。", encoding="utf-8")
    text, blocks = extract(txt)
    assert "第一段" in text
    assert len(blocks) == 2


def test_extract_rejects_unsupported_suffix(tmp_path: Path):
    path = tmp_path / "slides.pptx"
    path.write_text("x", encoding="utf-8")
    with pytest.raises(UnsupportedFormatError) as exc_info:
        extract(path)
    assert exc_info.value.code == "E_UNSUPPORTED_FORMAT"
    assert ".pptx" in exc_info.value.message
    assert "PPTX/XLSX are not supported" in exc_info.value.message


def test_extract_rejects_pdf_as_read_only(tmp_path: Path):
    path = tmp_path / "paper.pdf"
    path.write_text("x", encoding="utf-8")
    with pytest.raises(ReadOnlyFormatError) as exc_info:
        extract(path)
    assert exc_info.value.code == "E_FORMAT_READ_ONLY"
    assert "read-only" in exc_info.value.message
    assert "not implemented" in exc_info.value.message


def test_extract_writable_formats_unaffected(tmp_path: Path):
    md = tmp_path / "doc.md"
    md.write_text("# 标题\n\n正文。", encoding="utf-8")
    txt = tmp_path / "doc.txt"
    txt.write_text("第一段。\n\n第二段。", encoding="utf-8")
    html = tmp_path / "doc.html"
    html.write_text("<h1>标题</h1><p>正文。</p>", encoding="utf-8")

    for path, expected in ((md, "正文"), (txt, "第一段"), (html, "正文")):
        text, blocks = extract(path)
        assert expected in text
        assert blocks

    import docx

    document = docx.Document()
    document.add_heading("标题", level=1)
    document.add_paragraph("正文。")
    docx_path = tmp_path / "doc.docx"
    document.save(str(docx_path))
    text, blocks = extract(docx_path)
    assert "正文" in text
    assert any(b["type"] == "heading" for b in blocks)


def test_analyze_returns_stable_shape():
    scan = analyze(SAMPLE, genre="proposal")
    assert scan["meta"]["genre"] == "proposal"
    assert "quality_scores" in scan["summary"]
    assert isinstance(scan["pattern_hits"], list)


def test_helpers():
    assert _dimension_status(None) == "not_applicable"
    assert _dimension_status(10) == "fail"
    assert _dimension_status(50) == "warn"
    assert _dimension_status(90) == "pass"
    assert _title([{"type": "paragraph", "text": "x"}], "fallback") == "fallback"
    assert _title([{"type": "heading", "text": "标题"}], "fallback") == "标题"
    assert AuditConfig().max_issues == 60


def test_exit_code_mapping():
    assert _exit_code({"verdict": {"status": "pass"}}) == 0
    assert _exit_code({"verdict": {"status": "warn"}}) == 0
    assert _exit_code({"verdict": {"status": "fail"}}) == 1
    assert _exit_code({"verdict": {"status": "fail", "human_signoff_required": True}}) == 5
    assert _exit_code({"verdict": {"status": "needs_human"}}) == 5


def test_cli_in_process_writes_report(tmp_path: Path):
    out = tmp_path / "report.json"
    code = main(["audit", str(SAMPLE), "--genre", "proposal", "--json", str(out)])
    assert code == 5
    validate_report(json.loads(out.read_text(encoding="utf-8")))


def test_cli_missing_file_returns_2(capsys):
    assert main(["audit", str(ROOT / "missing.md")]) == 2
    assert "E_INPUT_NOT_FOUND" in capsys.readouterr().err


def test_cli_internal_error_returns_4(monkeypatch, capsys):
    def boom(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(cli_module, "audit", boom)
    assert main(["audit", str(SAMPLE)]) == 4
    assert "E_AUDIT_FAILED" in capsys.readouterr().err


def test_cli_needs_human_returns_5():
    assert main(["audit", str(FIXTURES / "outline.md"), "--genre", "proposal"]) == 5


def test_cli_validate_accepts_valid_report():
    assert main(["audit", str(SAMPLE), "--genre", "proposal", "--validate"]) == 5


def test_cli_engine_validation_failure_returns_4(monkeypatch, capsys):
    def boom(report):
        raise ValueError("invalid report")

    monkeypatch.setattr("doc_harness.audit.engine.validate_report", boom)
    assert main(["audit", str(SAMPLE), "--genre", "proposal", "--validate"]) == 4
    err = capsys.readouterr().err
    assert "E_AUDIT_FAILED" in err
    assert "Traceback" not in err


def test_bom_keeps_h1_title():
    report = audit(FIXTURES / "bom-title.md", genre="proposal")
    assert report["document"]["title"] == "BOM 标题"


def test_roadmap_l3_uses_real_section():
    report = audit(FIXTURES / "roadmap-other.md", genre="proposal")
    assert report["l3_proposals"]
    assert report["l3_proposals"][0]["section"] == "交付路径"


def _stable(report: dict) -> dict:
    import copy

    r = copy.deepcopy(report)
    r.pop("report_id", None)
    r.pop("created_at", None)
    r.get("run", {}).pop("run_id", None)
    return r


def test_report_is_deterministic_except_ids():
    a = audit(SAMPLE, genre="proposal")
    b = audit(SAMPLE, genre="proposal")
    assert _stable(a) == _stable(b)


def test_engine_coverage_policy_and_truncation(tmp_path):
    path = tmp_path / "many.md"
    path.write_text("# 文档\n\n" + "\n\n".join("赋能业务。" for _ in range(80)), encoding="utf-8")
    report = audit(path, genre="proposal")
    assert report["coverage"]["truncated"] is True
    assert report["policy"]["fail_on"] == ["P0"]
