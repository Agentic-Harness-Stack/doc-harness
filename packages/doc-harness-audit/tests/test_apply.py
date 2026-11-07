from __future__ import annotations

from pathlib import Path

import pytest
from doc_harness.audit import ApplyError, apply_rewrite, rewrite_document
from doc_harness.audit.cli import main
from doc_harness.contracts import SignoffRecord


def _signoff(
    result,
    decision: str = "approved",
    draft: str | None = None,
    expires: str = "2030-01-01T00:00:00+00:00",
) -> SignoffRecord:
    return SignoffRecord(
        signoff_id="S1",
        principal="owner",
        decision=decision,  # type: ignore[arg-type]
        draft_sha256=draft or result.draft.draft_sha256,
        signed_at="2026-11-07T00:00:00+00:00",
        expires_at=expires,
    )


def _run(tmp_path: Path, source_text: str, candidate_text: str):
    source = tmp_path / "source.md"
    candidate = tmp_path / "candidate.md"
    source.write_text(source_text, encoding="utf-8")
    candidate.write_text(candidate_text, encoding="utf-8")
    return source, candidate, rewrite_document(source, candidate)


def test_apply_copy_requires_signoff_and_leaves_source(tmp_path: Path) -> None:
    source, _, result = _run(tmp_path, "QPS 为 1000。\n", "系统 QPS 为 1000。\n")
    original = source.read_bytes()
    applied = apply_rewrite(source, result, _signoff(result), now="2026-11-07T00:00:00+00:00")
    assert applied.record.mode == "copy"
    assert applied.source_byte_unchanged is True
    assert source.read_bytes() == original
    assert Path(applied.record.output_path).read_text(encoding="utf-8") == result.draft.text


def test_apply_rejects_mismatch_expiry_and_blocked_draft(tmp_path: Path) -> None:
    source, _, result = _run(tmp_path, "QPS 为 1000。\n", "系统 QPS 为 1000。\n")
    with pytest.raises(ApplyError) as mismatch:
        apply_rewrite(source, result, _signoff(result, draft="0" * 64))
    assert mismatch.value.code == "E_SIGNOFF_MISMATCH"

    with pytest.raises(ApplyError) as expired:
        apply_rewrite(
            source,
            result,
            _signoff(result, expires="2020-01-01T00:00:00+00:00"),
            now="2026-11-07T00:00:00+00:00",
        )
    assert expired.value.code == "E_SIGNOFF_EXPIRED"

    blocked_source, _, blocked = _run(tmp_path, "QPS 为 1000。\n", "QPS 为 3000。\n")
    with pytest.raises(ApplyError) as blocked_error:
        apply_rewrite(blocked_source, blocked, _signoff(blocked))
    assert blocked_error.value.code == "E_APPLY_BLOCKED"


def test_apply_in_place_backs_up_source(tmp_path: Path) -> None:
    source, _, result = _run(tmp_path, "QPS 为 1000。\n", "系统 QPS 为 1000。\n")
    original = source.read_bytes()
    applied = apply_rewrite(
        source,
        result,
        _signoff(result),
        in_place=True,
        now="2026-11-07T00:00:00+00:00",
    )
    assert applied.record.mode == "in_place"
    assert applied.source_byte_unchanged is False
    assert source.read_text(encoding="utf-8") == result.draft.text
    backup = Path(applied.record.backup_path)
    assert backup.exists() and backup.read_bytes() == original


def test_docx_apply_is_explicitly_pending(tmp_path: Path) -> None:
    from docx import Document

    _markdown_source, _, result = _run(tmp_path, "QPS 为 1000。\n", "系统 QPS 为 1000。\n")
    source = tmp_path / "source.docx"
    document = Document()
    document.add_paragraph("QPS 为 1000。")
    document.save(source)
    with pytest.raises(ApplyError) as error:
        apply_rewrite(source, result, _signoff(result))
    assert error.value.code == "E_DOCX_TRACK_CHANGES_PENDING"


def test_apply_cli_writes_copy_and_record(tmp_path: Path) -> None:
    source, candidate, result = _run(tmp_path, "QPS 为 1000。\n", "系统 QPS 为 1000。\n")
    signoff = tmp_path / "signoff.json"
    signoff.write_text(_signoff(result).model_dump_json(), encoding="utf-8")
    output = tmp_path / "fixed.md"
    record = tmp_path / "apply.json"
    original = source.read_bytes()
    assert (
        main(
            [
                "apply",
                str(source),
                "--candidate",
                str(candidate),
                "--signoff",
                str(signoff),
                "--output",
                str(output),
                "--json",
                str(record),
            ]
        )
        == 0
    )
    assert source.read_bytes() == original
    assert output.exists()
    assert record.exists()
