from __future__ import annotations

import base64
import hashlib
import os
from pathlib import Path

import pytest
from doc_harness.audit import (
    ApplyError,
    apply_rewrite,
    rewrite_document,
    sign_signoff,
    verify_signoff,
)
from doc_harness.audit.apply import verification_digest
from doc_harness.audit.cli import main
from doc_harness.audit.ingest import extract
from doc_harness.contracts import SignoffRecord

KEY = "test-signoff-key"
KEY_ENV = "DOC_HARNESS_SIGNOFF_KEY"
NOW = "2026-11-07T00:00:00+00:00"
EXPIRES = "2030-01-01T00:00:00+00:00"


def _candidate(result) -> bytes:
    return base64.b64decode(result.candidate_b64)


def _signoff(
    result,
    *,
    decision: str = "approved",
    draft: str | None = None,
    expires: str = EXPIRES,
    key: str = KEY,
) -> SignoffRecord:
    previous = os.environ.get(KEY_ENV)
    os.environ[KEY_ENV] = key
    try:
        return sign_signoff(
            draft_sha256=draft or result.draft.draft_sha256,
            source_sha256=result.draft.source_sha256,
            verification_sha256=verification_digest(result.verification),
            candidate_sha256=result.candidate_sha256,
            principal="owner",
            decision=decision,  # type: ignore[arg-type]
            expires_at=expires,
            signed_at=NOW,
        )
    finally:
        if previous is None:
            os.environ.pop(KEY_ENV, None)
        else:
            os.environ[KEY_ENV] = previous


@pytest.fixture(autouse=True)
def _signoff_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(KEY_ENV, KEY)


def _run(tmp_path: Path, source_text: str, candidate_text: str):
    source = tmp_path / "source.md"
    candidate = tmp_path / "candidate.md"
    source.write_text(source_text, encoding="utf-8")
    candidate.write_text(candidate_text, encoding="utf-8")
    return source, candidate, rewrite_document(source, candidate)


def test_apply_copy_requires_signoff_and_leaves_source(tmp_path: Path) -> None:
    source, _, result = _run(tmp_path, "QPS 为 1000。\n", "系统 QPS 为 1000。\n")
    applied = apply_rewrite(source, result, _signoff(result))
    assert applied.record.mode == "copy" and applied.source_byte_unchanged is True
    assert Path(applied.record.output_path).read_bytes() == _candidate(result)
    with pytest.raises(ApplyError):
        apply_rewrite(source, result, _signoff(result), output=tmp_path / "out.docx")
    existing = tmp_path / "existing.md"
    existing.write_text("old\n", encoding="utf-8")
    with pytest.raises(ApplyError):
        apply_rewrite(source, result, _signoff(result), output=existing)
    tampered = result.model_copy(update={"candidate_b64": base64.b64encode(b"changed\n").decode()})
    with pytest.raises(ApplyError):
        apply_rewrite(source, tampered, _signoff(result), output=tmp_path / "tamper.md")
    empty = result.model_copy(update={"candidate_b64": ""})
    with pytest.raises(ApplyError):
        apply_rewrite(source, empty, _signoff(result), output=tmp_path / "empty.md")
    in_place = apply_rewrite(source, result, _signoff(result), in_place=True)
    assert in_place.record.mode == "in_place"
    assert source.read_bytes() == _candidate(result)


def test_apply_rejects_rejected_unverified_and_unbounded_signoff(tmp_path: Path) -> None:
    source, _, result = _run(tmp_path, "QPS 为 1000。\n", "系统 QPS 为 1000。\n")
    with pytest.raises(ApplyError) as rejected:
        apply_rewrite(source, result, _signoff(result, decision="rejected"))
    assert rejected.value.code == "E_SIGNOFF_REJECTED"
    with pytest.raises(ApplyError) as wrong_key:
        apply_rewrite(source, result, _signoff(result, key="other-signoff-key"))
    assert wrong_key.value.code == "E_SIGNOFF_INVALID"
    unsigned = _signoff(result).model_copy(update={"signature": ""})
    with pytest.raises(ApplyError) as no_signature:
        apply_rewrite(source, result, unsigned)
    assert no_signature.value.code == "E_SIGNOFF_UNSIGNED"
    with pytest.raises(ApplyError) as no_expiry:
        apply_rewrite(source, result, _signoff(result, expires=""))
    assert no_expiry.value.code == "E_SIGNOFF_NO_EXPIRY"
    with pytest.raises(ApplyError) as naive_expiry:
        apply_rewrite(source, result, _signoff(result, expires="2030-01-01T00:00:00"))
    assert naive_expiry.value.code == "E_SIGNOFF_INVALID"


def test_apply_rejects_mismatch_expiry_and_blocked_draft(tmp_path: Path) -> None:
    source, _, result = _run(tmp_path, "QPS 为 1000。\n", "系统 QPS 为 1000。\n")
    with pytest.raises(ApplyError) as mismatch:
        apply_rewrite(source, result, _signoff(result, draft="0" * 64))
    assert mismatch.value.code == "E_SIGNOFF_MISMATCH"
    with pytest.raises(ApplyError) as expired:
        apply_rewrite(source, result, _signoff(result, expires="2020-01-01T00:00:00+00:00"))
    assert expired.value.code == "E_SIGNOFF_EXPIRED"
    blocked_source, _, blocked = _run(tmp_path, "QPS 为 1000。\n", "QPS 为 3000。\n")
    with pytest.raises(ApplyError) as blocked_error:
        apply_rewrite(blocked_source, blocked, _signoff(blocked))
    assert blocked_error.value.code == "E_APPLY_BLOCKED"


def test_apply_binds_signoff_and_draft_to_source(tmp_path: Path) -> None:
    _source, _, result = _run(tmp_path, "QPS 为 1000。\n", "系统 QPS 为 1000。\n")
    other = tmp_path / "other.md"
    other.write_text("另一个文件\n", encoding="utf-8")
    with pytest.raises(ApplyError) as signoff_mismatch:
        apply_rewrite(other, result, _signoff(result))
    assert signoff_mismatch.value.code == "E_SIGNOFF_SOURCE_MISMATCH"
    source = tmp_path / "source.md"
    forged = result.model_copy(
        update={
            "draft": result.draft.model_copy(
                update={"source_sha256": hashlib.sha256(extract(other)[0].encode()).hexdigest()}
            )
        }
    )
    with pytest.raises(ApplyError) as draft_mismatch:
        apply_rewrite(source, forged, _signoff(result))
    assert draft_mismatch.value.code == "E_SOURCE_MISMATCH"
    forged_verification = result.model_copy(
        update={"verification": result.verification.model_copy(update={"over_editing": 0.9})}
    )
    with pytest.raises(ApplyError) as verification_mismatch:
        apply_rewrite(source, forged_verification, _signoff(result))
    assert verification_mismatch.value.code == "E_VERIFICATION_MISMATCH"


def test_apply_in_place_requires_explicit_mode(tmp_path: Path) -> None:
    source, _, result = _run(tmp_path, "QPS 为 1000。\n", "系统 QPS 为 1000。\n")
    with pytest.raises(ApplyError) as implicit:
        apply_rewrite(source, result, _signoff(result), output=source)
    assert implicit.value.code == "E_IN_PLACE_REQUIRED"
    with pytest.raises(ApplyError) as conflict:
        apply_rewrite(
            source,
            result,
            _signoff(result),
            output=tmp_path / "other.md",
            in_place=True,
        )
    assert conflict.value.code == "E_IN_PLACE_OUTPUT_CONFLICT"


def test_structured_markdown_preserves_markers(tmp_path: Path) -> None:
    source = tmp_path / "source.md"
    candidate = tmp_path / "candidate.md"
    source.write_text("- 这是项目 QPS 为 1000，保持稳定。\n", encoding="utf-8")
    candidate.write_text("- 这是项目系统 QPS 为 1000，保持稳定。\n", encoding="utf-8")
    result = rewrite_document(source, candidate)
    applied = apply_rewrite(source, result, _signoff(result))
    output = Path(applied.record.output_path).read_bytes()
    assert output == _candidate(result) and output.startswith(b"- ")


def test_crlf_is_preserved(tmp_path: Path) -> None:
    source = tmp_path / "source.md"
    candidate = tmp_path / "candidate.md"
    source.write_bytes("QPS 为 1000。\r\n".encode())
    candidate.write_bytes("系统 QPS 为 1000。\r\n".encode())
    result = rewrite_document(source, candidate)
    applied = apply_rewrite(source, result, _signoff(result))
    assert Path(applied.record.output_path).read_bytes() == _candidate(result)


def test_bom_preserved_and_invalid_utf8_rejected(tmp_path: Path) -> None:
    source = tmp_path / "source.md"
    candidate = tmp_path / "candidate.md"
    source.write_bytes(b"\xef\xbb\xbfQPS \xe4\xb8\xba 1000\xe3\x80\x82\n")
    candidate.write_bytes(b"\xef\xbb\xbf\xe7\xb3\xbb\xe7\xbb\x9f QPS \xe4\xb8\xba 1000\xe3\x80\x82\n")
    result = rewrite_document(source, candidate)
    applied = apply_rewrite(source, result, _signoff(result))
    assert Path(applied.record.output_path).read_bytes().startswith(b"\xef\xbb\xbf")
    bad = tmp_path / "bad.md"
    bad.write_bytes(b"\xff")
    with pytest.raises(UnicodeDecodeError):
        rewrite_document(source, bad)


def test_html_apply_pending(tmp_path: Path) -> None:
    source = tmp_path / "source.html"
    candidate = tmp_path / "candidate.html"
    source.write_text("<p>这是项目 QPS 为 1000，保持稳定。</p>\n", encoding="utf-8")
    candidate.write_text("<p>这是项目系统 QPS 为 1000，保持稳定。</p>\n", encoding="utf-8")
    result = rewrite_document(source, candidate)
    result = result.model_copy(update={"verification": result.verification.model_copy(update={"blocked": False})})
    with pytest.raises(ApplyError) as error:
        apply_rewrite(source, result, _signoff(result))
    assert error.value.code == "E_HTML_APPLY_PENDING"


def test_docx_track_changes_copy(tmp_path: Path) -> None:
    from docx import Document
    from docx_revisions import RevisionDocument

    source = tmp_path / "source.docx"
    candidate = tmp_path / "candidate.docx"
    original_doc = Document()
    original_doc.add_paragraph("这是项目 QPS 为 1000，保持稳定。")
    original_doc.save(source)
    candidate_doc = Document()
    candidate_doc.add_paragraph("这是项目系统 QPS 为 1000，保持稳定。")
    candidate_doc.save(candidate)
    original = source.read_bytes()
    result = rewrite_document(source, candidate)
    applied = apply_rewrite(source, result, _signoff(result))
    assert source.read_bytes() == original
    output = Path(applied.record.output_path)
    assert output.exists()
    revised = RevisionDocument(str(output))
    assert any(paragraph.has_track_changes for paragraph in revised.paragraphs)
    assert revised.paragraphs[0].accepted_text == "这是项目系统 QPS 为 1000，保持稳定。"


def _save_docx(path: Path, build) -> None:
    from docx import Document

    document = Document()
    build(document)
    document.save(path)


def _docx_case(tmp_path: Path, build_source, build_candidate) -> tuple[Path, Path]:
    source = tmp_path / "source.docx"
    candidate = tmp_path / "candidate.docx"
    _save_docx(source, build_source)
    _save_docx(candidate, build_candidate)
    return source, candidate


def test_docx_tables_fail_closed_without_output(tmp_path: Path) -> None:
    from docx import Document

    source, candidate = _docx_case(
        tmp_path,
        lambda document: document.add_paragraph("QPS 为 1000。"),
        lambda document: (
            document.add_paragraph("系统 QPS 为 1000。"),
            document.add_table(rows=1, cols=1),
        ),
    )
    result = rewrite_document(source, candidate)
    output = tmp_path / "out.docx"
    with pytest.raises(ApplyError) as error:
        apply_rewrite(source, result, _signoff(result), output=output)
    assert error.value.code == "E_DOCX_TABLE_UNSUPPORTED"
    assert not output.exists()

    table_source = tmp_path / "table-source.docx"
    document = Document()
    document.add_paragraph("QPS 为 1000。")
    document.add_table(rows=1, cols=1)
    document.save(table_source)
    result = rewrite_document(table_source, candidate)
    with pytest.raises(ApplyError) as error:
        apply_rewrite(table_source, result, _signoff(result), output=output)
    assert error.value.code == "E_DOCX_TABLE_UNSUPPORTED"
    assert not output.exists()


def test_docx_in_place_is_refused_without_output(tmp_path: Path) -> None:
    source, candidate = _docx_case(
        tmp_path,
        lambda document: document.add_paragraph("QPS 为 1000。"),
        lambda document: document.add_paragraph("系统 QPS 为 1000。"),
    )
    original = source.read_bytes()
    result = rewrite_document(source, candidate)
    with pytest.raises(ApplyError) as error:
        apply_rewrite(source, result, _signoff(result), in_place=True)
    assert error.value.code == "E_DOCX_IN_PLACE"
    assert source.read_bytes() == original
    assert not source.with_name("source.fixed.docx").exists()


def test_docx_paragraph_count_change_fails_closed(tmp_path: Path) -> None:
    source, candidate = _docx_case(
        tmp_path,
        lambda document: document.add_paragraph("QPS 为 1000。"),
        lambda document: (
            document.add_paragraph("系统 QPS 为 1000。"),
            document.add_paragraph(""),
        ),
    )
    original = source.read_bytes()
    result = rewrite_document(source, candidate)
    output = tmp_path / "out.docx"
    with pytest.raises(ApplyError) as error:
        apply_rewrite(source, result, _signoff(result), output=output)
    assert error.value.code == "E_DOCX_STRUCTURE"
    assert not output.exists()
    assert source.read_bytes() == original


def test_docx_aux_difference_fails_closed_without_output(tmp_path: Path) -> None:
    def source(document) -> None:
        document.sections[0].header.paragraphs[0].text = "Header"
        document.add_paragraph("QPS 为 1000。")

    def candidate(document) -> None:
        document.sections[0].header.paragraphs[0].text = "Other"
        document.add_paragraph("系统 QPS 为 1000。")

    source_path, candidate_path = _docx_case(tmp_path, source, candidate)
    result = rewrite_document(source_path, candidate_path)
    output = tmp_path / "out.docx"
    with pytest.raises(ApplyError) as error:
        apply_rewrite(source_path, result, _signoff(result), output=output)
    assert error.value.code == "E_DOCX_AUX_UNSUPPORTED"
    assert not output.exists()


def test_docx_identical_aux_is_preserved_without_materializing_parts(tmp_path: Path) -> None:
    from docx import Document

    def source(document) -> None:
        document.sections[0].header.paragraphs[0].text = "Header"
        document.add_paragraph("QPS 为 1000。")

    def candidate(document) -> None:
        document.sections[0].header.paragraphs[0].text = "Header"
        document.add_paragraph("系统 QPS 为 1000。")

    source_path, candidate_path = _docx_case(tmp_path, source, candidate)
    result = rewrite_document(source_path, candidate_path)
    applied = apply_rewrite(source_path, result, _signoff(result))
    output = Document(applied.record.output_path)
    assert output.sections[0].header.paragraphs[0].text == "Header"
    names = [str(part.partname) for part in output.part.package.parts]
    assert [name for name in names if "/header" in name] == ["/word/header1.xml"]
    assert not [name for name in names if "/footer" in name]


def test_docx_section_layout_change_fails_closed(tmp_path: Path) -> None:
    from docx.enum.section import WD_ORIENT

    def source(document) -> None:
        document.add_paragraph("QPS 为 1000。")

    def candidate(document) -> None:
        section = document.sections[0]
        section.orientation = WD_ORIENT.LANDSCAPE
        section.page_width, section.page_height = section.page_height, section.page_width
        document.add_paragraph("系统 QPS 为 1000。")

    source_path, candidate_path = _docx_case(tmp_path, source, candidate)
    original = source_path.read_bytes()
    result = rewrite_document(source_path, candidate_path)
    output = tmp_path / "out.docx"
    with pytest.raises(ApplyError) as error:
        apply_rewrite(source_path, result, _signoff(result), output=output)
    assert error.value.code == "E_DOCX_FORMATTING"
    assert not output.exists()
    assert source_path.read_bytes() == original


def test_docx_formatting_only_candidate_fails_closed(tmp_path: Path) -> None:
    def source(document) -> None:
        paragraph = document.add_paragraph()
        run = paragraph.add_run("Formatting only")
        run.bold = True

    source_path, candidate_path = _docx_case(
        tmp_path,
        source,
        lambda document: document.add_paragraph("Formatting only"),
    )
    original = source_path.read_bytes()
    result = rewrite_document(source_path, candidate_path)
    output = tmp_path / "out.docx"
    with pytest.raises(ApplyError) as error:
        apply_rewrite(source_path, result, _signoff(result), output=output)
    assert error.value.code == "E_DOCX_FORMATTING"
    assert not output.exists()
    assert source_path.read_bytes() == original


def test_docx_direct_formatting_is_preserved(tmp_path: Path) -> None:
    from docx_revisions import RevisionDocument

    def source(document) -> None:
        paragraph = document.add_paragraph()
        run = paragraph.add_run("The quick brown fox")
        run.bold = True

    def candidate(document) -> None:
        paragraph = document.add_paragraph()
        run = paragraph.add_run("The quick brown cat")
        run.bold = True

    source_path, candidate_path = _docx_case(tmp_path, source, candidate)
    result = rewrite_document(source_path, candidate_path)
    applied = apply_rewrite(source_path, result, _signoff(result))
    revised = RevisionDocument(applied.record.output_path)
    revised.accept_all()
    paragraph = revised.paragraphs[0]
    assert paragraph.text == "The quick brown cat"
    assert len(paragraph.runs) == 1
    assert paragraph.runs[0].bold is True
    assert paragraph.runs[0]._r.rPr is not None


def test_docx_mixed_source_formatting_fails_closed(tmp_path: Path) -> None:
    def source(document) -> None:
        paragraph = document.add_paragraph()
        paragraph.add_run("old").bold = True
        paragraph.add_run(" text")

    source_path, candidate_path = _docx_case(
        tmp_path,
        source,
        lambda document: document.add_paragraph("new text"),
    )
    result = rewrite_document(source_path, candidate_path)
    output = tmp_path / "out.docx"
    with pytest.raises(ApplyError) as error:
        apply_rewrite(source_path, result, _signoff(result), output=output)
    assert error.value.code == "E_DOCX_FORMATTING"
    assert not output.exists()


def test_docx_candidate_style_definition_change_fails_closed(tmp_path: Path) -> None:
    def candidate(document) -> None:
        document.styles["Normal"].font.bold = True
        document.add_paragraph("Formatting only")

    source_path, candidate_path = _docx_case(
        tmp_path,
        lambda document: document.add_paragraph("Formatting only"),
        candidate,
    )
    result = rewrite_document(source_path, candidate_path)
    output = tmp_path / "out.docx"
    with pytest.raises(ApplyError) as error:
        apply_rewrite(source_path, result, _signoff(result), output=output)
    assert error.value.code == "E_DOCX_FORMATTING"
    assert not output.exists()


def test_docx_style_cycle_fails_closed() -> None:
    from doc_harness.audit.apply import _style_chain

    class _Style:
        def __init__(self, style_id: str, parent=None) -> None:
            self.style_id = style_id
            self.base_style = parent
            self.name = style_id

    first = _Style("first")
    second = _Style("second", first)
    first.base_style = second
    with pytest.raises(ApplyError) as error:
        list(_style_chain(first))
    assert error.value.code == "E_DOCX_FORMATTING"


def test_docx_note_signatures_ignore_separators_and_detect_endnotes() -> None:
    from types import SimpleNamespace

    from doc_harness.audit.apply import _note_signatures
    from docx.oxml.ns import nsdecls

    ns = nsdecls("w")

    def part(name: str, body: str):
        return SimpleNamespace(partname=name, blob=body.encode("utf-8"))

    separator_only = f'<w:footnotes {ns}><w:footnote w:type="separator" w:id="-1"/></w:footnotes>'
    document = SimpleNamespace(
        part=SimpleNamespace(
            package=SimpleNamespace(parts=[part("/word/footnotes.xml", separator_only)]),
        )
    )
    assert _note_signatures(document) == []

    real_note = (
        f'<w:footnotes {ns}><w:footnote w:type="separator" w:id="-1"/>'
        '<w:footnote w:id="1"><w:p><w:r><w:t>note</w:t></w:r></w:p></w:footnote></w:footnotes>'
    )
    endnote = f'<w:endnotes {ns}><w:endnote w:id="1"><w:p><w:r><w:t>end</w:t></w:r></w:p></w:endnote></w:endnotes>'
    document = SimpleNamespace(
        part=SimpleNamespace(
            package=SimpleNamespace(
                parts=[
                    part("/word/footnotes.xml", real_note),
                    part("/word/endnotes.xml", endnote),
                ]
            ),
        )
    )
    assert [name for name, _ in _note_signatures(document)] == ["footnotes.xml", "endnotes.xml"]


def test_signoff_cli_and_apply_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(KEY_ENV, KEY)
    source, candidate, result = _run(tmp_path, "QPS 为 1000。\n", "系统 QPS 为 1000。\n")
    signoff_path = tmp_path / "signoff.json"
    assert (
        main(
            [
                "signoff",
                "--draft-sha256",
                result.draft.draft_sha256,
                "--source-sha256",
                result.draft.source_sha256,
                "--verification-sha256",
                verification_digest(result.verification),
                "--candidate-sha256",
                result.candidate_sha256,
                "--principal",
                "owner",
                "--expires-at",
                EXPIRES,
                "--out",
                str(signoff_path),
            ]
        )
        == 0
    )
    record = SignoffRecord.model_validate_json(signoff_path.read_text(encoding="utf-8"))
    verify_signoff(record)
    output = tmp_path / "fixed.md"
    apply_record = tmp_path / "apply.json"
    original = source.read_bytes()
    assert (
        main(
            [
                "apply",
                str(source),
                "--candidate",
                str(candidate),
                "--signoff",
                str(signoff_path),
                "--output",
                str(output),
                "--json",
                str(apply_record),
            ]
        )
        == 0
    )
    assert source.read_bytes() == original and output.exists() and apply_record.exists()
    assert (
        main(
            [
                "apply",
                str(source),
                "--candidate",
                str(candidate),
                "--signoff",
                str(signoff_path),
                "--output",
                str(output),
                "--json",
                str(output),
            ]
        )
        == 2
    )
    assert (
        main(
            [
                "apply",
                str(source),
                "--candidate",
                str(candidate),
                "--signoff",
                str(signoff_path),
                "--json",
                str(source.with_name("source.fixed.md")),
            ]
        )
        == 2
    )
