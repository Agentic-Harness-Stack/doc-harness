from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from doc_harness.audit import (
    ApplyError,
    apply_rewrite,
    rewrite_document,
    sign_signoff,
    verify_signoff,
)
from doc_harness.audit.cli import main
from doc_harness.audit.ingest import extract
from doc_harness.contracts import SignoffRecord

KEY = "test-signoff-key"
NOW = "2026-11-07T00:00:00+00:00"
EXPIRES = "2030-01-01T00:00:00+00:00"


def _signoff(
    result,
    *,
    decision: str = "approved",
    draft: str | None = None,
    expires: str = EXPIRES,
    key: str = KEY,
) -> SignoffRecord:
    return sign_signoff(
        draft_sha256=draft or result.draft.draft_sha256,
        principal="owner",
        decision=decision,  # type: ignore[arg-type]
        expires_at=expires,
        signed_at=NOW,
        key=key,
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
    applied = apply_rewrite(source, result, _signoff(result), now=NOW, key=KEY)
    assert applied.record.mode == "copy"
    assert applied.source_byte_unchanged is True
    assert source.read_bytes() == original
    assert Path(applied.record.output_path).read_text(encoding="utf-8") == result.draft.text


def test_apply_rejects_rejected_unverified_and_unbounded_signoff(tmp_path: Path) -> None:
    source, _, result = _run(tmp_path, "QPS 为 1000。\n", "系统 QPS 为 1000。\n")
    with pytest.raises(ApplyError) as rejected:
        apply_rewrite(source, result, _signoff(result, decision="rejected"), now=NOW, key=KEY)
    assert rejected.value.code == "E_SIGNOFF_REJECTED"

    with pytest.raises(ApplyError) as wrong_key:
        apply_rewrite(source, result, _signoff(result, key="other-key"), now=NOW, key=KEY)
    assert wrong_key.value.code == "E_SIGNOFF_INVALID"

    unsigned = _signoff(result).model_copy(update={"signature": ""})
    with pytest.raises(ApplyError) as no_signature:
        apply_rewrite(source, result, unsigned, now=NOW, key=KEY)
    assert no_signature.value.code == "E_SIGNOFF_UNSIGNED"

    with pytest.raises(ApplyError) as no_expiry:
        apply_rewrite(source, result, _signoff(result, expires=""), now=NOW, key=KEY)
    assert no_expiry.value.code == "E_SIGNOFF_NO_EXPIRY"

    with pytest.raises(ApplyError) as naive_expiry:
        apply_rewrite(
            source,
            result,
            _signoff(result, expires="2030-01-01T00:00:00"),
            now=NOW,
            key=KEY,
        )
    assert naive_expiry.value.code == "E_SIGNOFF_INVALID"


def test_apply_rejects_mismatch_expiry_and_blocked_draft(tmp_path: Path) -> None:
    source, _, result = _run(tmp_path, "QPS 为 1000。\n", "系统 QPS 为 1000。\n")
    with pytest.raises(ApplyError) as mismatch:
        apply_rewrite(source, result, _signoff(result, draft="0" * 64), now=NOW, key=KEY)
    assert mismatch.value.code == "E_SIGNOFF_MISMATCH"

    with pytest.raises(ApplyError) as expired:
        apply_rewrite(
            source,
            result,
            _signoff(result, expires="2020-01-01T00:00:00+00:00"),
            now=NOW,
            key=KEY,
        )
    assert expired.value.code == "E_SIGNOFF_EXPIRED"

    blocked_source, _, blocked = _run(tmp_path, "QPS 为 1000。\n", "QPS 为 3000。\n")
    with pytest.raises(ApplyError) as blocked_error:
        apply_rewrite(blocked_source, blocked, _signoff(blocked), now=NOW, key=KEY)
    assert blocked_error.value.code == "E_APPLY_BLOCKED"


def test_apply_binds_draft_to_source(tmp_path: Path) -> None:
    _source, _, result = _run(tmp_path, "QPS 为 1000。\n", "系统 QPS 为 1000。\n")
    other = tmp_path / "other.md"
    other.write_text("另一个文件\n", encoding="utf-8")
    with pytest.raises(ApplyError) as mismatch:
        apply_rewrite(other, result, _signoff(result), now=NOW, key=KEY)
    assert mismatch.value.code == "E_SOURCE_MISMATCH"


def test_apply_in_place_requires_explicit_mode(tmp_path: Path) -> None:
    source, _, result = _run(tmp_path, "QPS 为 1000。\n", "系统 QPS 为 1000。\n")
    with pytest.raises(ApplyError) as implicit:
        apply_rewrite(source, result, _signoff(result), output=source, now=NOW, key=KEY)
    assert implicit.value.code == "E_IN_PLACE_REQUIRED"
    with pytest.raises(ApplyError) as conflict:
        apply_rewrite(
            source,
            result,
            _signoff(result),
            output=tmp_path / "other.md",
            in_place=True,
            now=NOW,
            key=KEY,
        )
    assert conflict.value.code == "E_IN_PLACE_OUTPUT_CONFLICT"


def test_apply_in_place_backs_up_source(tmp_path: Path) -> None:
    source, _, result = _run(tmp_path, "QPS 为 1000。\n", "系统 QPS 为 1000。\n")
    original = source.read_bytes()
    applied = apply_rewrite(
        source,
        result,
        _signoff(result),
        in_place=True,
        now=NOW,
        key=KEY,
    )
    assert applied.record.mode == "in_place"
    assert applied.source_byte_unchanged is False
    assert source.read_text(encoding="utf-8") == result.draft.text
    backup = Path(applied.record.backup_path)
    assert backup.exists() and backup.read_bytes() == original


def test_apply_rejects_bad_output_paths_and_tampered_artifacts(tmp_path: Path) -> None:
    source, _, result = _run(tmp_path, "QPS 为 1000。\n", "系统 QPS 为 1000。\n")
    with pytest.raises(ApplyError) as suffix:
        apply_rewrite(source, result, _signoff(result), output=tmp_path / "out.docx", now=NOW, key=KEY)
    assert suffix.value.code == "E_OUTPUT_SUFFIX"
    existing = tmp_path / "existing.md"
    existing.write_text("old\n", encoding="utf-8")
    with pytest.raises(ApplyError) as exists:
        apply_rewrite(source, result, _signoff(result), output=existing, now=NOW, key=KEY)
    assert exists.value.code == "E_OUTPUT_EXISTS"

    tampered = result.model_copy(update={"draft": result.draft.model_copy(update={"text": "changed\n"})})
    with pytest.raises(ApplyError) as tamper:
        apply_rewrite(source, tampered, _signoff(result), now=NOW, key=KEY)
    assert tamper.value.code == "E_DRAFT_TAMPERED"

    empty = result.model_copy(update={"draft": result.draft.model_copy(update={"text": ""})})
    with pytest.raises(ApplyError) as empty_error:
        apply_rewrite(source, empty, _signoff(result), now=NOW, key=KEY)
    assert empty_error.value.code == "E_EMPTY_DRAFT"


def test_docx_apply_is_explicitly_pending(tmp_path: Path) -> None:
    from docx import Document

    _markdown_source, _, markdown_result = _run(tmp_path, "QPS 为 1000。\n", "系统 QPS 为 1000。\n")
    source = tmp_path / "source.docx"
    document = Document()
    document.add_paragraph("QPS 为 1000。")
    document.save(source)
    draft = markdown_result.draft.model_copy(
        update={"source_sha256": hashlib.sha256(extract(source)[0].encode()).hexdigest()}
    )
    result = markdown_result.model_copy(update={"draft": draft})
    with pytest.raises(ApplyError) as error:
        apply_rewrite(source, result, _signoff(result), now=NOW, key=KEY)
    assert error.value.code == "E_DOCX_TRACK_CHANGES_PENDING"
    assert not (tmp_path / "source.fixed.docx").exists()


def test_signoff_cli_and_apply_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DOC_HARNESS_SIGNOFF_KEY", KEY)
    source, candidate, result = _run(tmp_path, "QPS 为 1000。\n", "系统 QPS 为 1000。\n")
    signoff_path = tmp_path / "signoff.json"
    assert (
        main(
            [
                "signoff",
                "--draft-sha256",
                result.draft.draft_sha256,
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
    verify_signoff(record, key=KEY, now=NOW)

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
    assert source.read_bytes() == original
    assert output.exists()
    assert apply_record.exists()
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
