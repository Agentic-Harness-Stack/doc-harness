"""Gated apply: a verified draft plus an authenticated sign-off can write a copy."""

from __future__ import annotations

import base64
import contextlib
import copy
import hashlib
import hmac
import json
import os
import stat
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from doc_harness.contracts import (
    ApplyMode,
    ApplyRecord,
    ApplyResult,
    DocHarnessError,
    RewriteResult,
    RewriteVerification,
    SignoffDecision,
    SignoffRecord,
)

from .ingest import extract
from .ingest.formats import ensure_supported

SIGNOFF_KEY_ENV = "DOC_HARNESS_SIGNOFF_KEY"
SIGNOFF_ALGORITHM = "hmac-sha256-v2"


class ApplyError(DocHarnessError):
    """Raised when an apply is blocked by policy or an invalid sign-off."""


def _sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha_file(path: Path) -> str:
    return _sha_bytes(path.read_bytes())


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _key(value: str | None = None) -> bytes:
    secret = value if value is not None else os.environ.get(SIGNOFF_KEY_ENV)
    if not secret:
        raise ApplyError(
            "E_SIGNOFF_KEY_MISSING",
            f"sign-off key is missing; set {SIGNOFF_KEY_ENV}",
        )
    if len(secret) < 16:
        raise ApplyError("E_SIGNOFF_KEY_WEAK", "sign-off key must be at least 16 characters")
    return secret.encode("utf-8")


def verification_digest(verification: RewriteVerification) -> str:
    data = verification.model_dump(mode="json")
    canonical = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return _sha_bytes(canonical.encode("utf-8"))


def _payload(signoff: SignoffRecord) -> bytes:
    data = signoff.model_dump(mode="json", exclude={"signature"})
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _signature(signoff: SignoffRecord) -> str:
    return hmac.new(_key(), _payload(signoff), hashlib.sha256).hexdigest()


def sign_signoff(
    *,
    draft_sha256: str,
    source_sha256: str,
    verification_sha256: str,
    candidate_sha256: str,
    principal: str,
    expires_at: str,
    decision: SignoffDecision = "approved",
    scope: list[str] | None = None,
    rationale: str = "",
    key_id: str = "default",
    signed_at: str | None = None,
) -> SignoffRecord:
    record = SignoffRecord(
        signoff_id="SO-"
        + hashlib.sha256(
            f"{principal}|{draft_sha256}|{candidate_sha256}|{decision}|{expires_at}|{signed_at or _now()}".encode()
        ).hexdigest()[:16],
        principal=principal,
        decision=decision,
        draft_sha256=draft_sha256,
        source_sha256=source_sha256,
        verification_sha256=verification_sha256,
        candidate_sha256=candidate_sha256,
        scope=list(scope or []),
        signed_at=signed_at or _now(),
        expires_at=expires_at,
        rationale=rationale,
        algorithm=SIGNOFF_ALGORITHM,
        key_id=key_id,
    )
    return record.model_copy(update={"signature": _signature(record)})


def _parse_instant(value: str, field: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise ApplyError("E_SIGNOFF_INVALID", f"sign-off {field} is not RFC 3339") from exc
    if parsed.tzinfo is None:
        raise ApplyError("E_SIGNOFF_INVALID", f"sign-off {field} must include an offset")
    return parsed


def verify_signoff(signoff: SignoffRecord) -> None:
    if signoff.decision != "approved":
        raise ApplyError("E_SIGNOFF_REJECTED", "sign-off record is not approved")
    if signoff.algorithm != SIGNOFF_ALGORITHM:
        raise ApplyError("E_SIGNOFF_UNSUPPORTED", f"unsupported sign-off algorithm: {signoff.algorithm}")
    if not signoff.signature:
        raise ApplyError("E_SIGNOFF_UNSIGNED", "sign-off record has no signature")
    expected = _signature(signoff)
    if not hmac.compare_digest(expected, signoff.signature):
        raise ApplyError("E_SIGNOFF_INVALID", "sign-off signature does not verify")
    if not signoff.expires_at:
        raise ApplyError("E_SIGNOFF_NO_EXPIRY", "sign-off must have an expiry")
    if _parse_instant(_now(), "now") > _parse_instant(signoff.expires_at, "expiry"):
        raise ApplyError("E_SIGNOFF_EXPIRED", "sign-off has expired")


def _check_signoff(signoff: SignoffRecord, result: RewriteResult) -> None:
    verify_signoff(signoff)
    if signoff.verification_sha256 != verification_digest(result.verification):
        raise ApplyError("E_VERIFICATION_MISMATCH", "sign-off does not match the verification")
    if signoff.scope and set(result.draft.applied_unit_ids) - set(signoff.scope):
        raise ApplyError("E_SIGNOFF_SCOPE", "sign-off does not cover every applied unit")
    if signoff.candidate_sha256 != result.candidate_sha256:
        raise ApplyError("E_CANDIDATE_MISMATCH", "sign-off does not match the verified candidate")
    if signoff.draft_sha256 != result.draft.draft_sha256:
        raise ApplyError(
            "E_SIGNOFF_MISMATCH",
            "sign-off does not match the verified draft",
            {"signoff_draft": signoff.draft_sha256, "draft": result.draft.draft_sha256},
        )


def _run_fingerprint(run) -> tuple[object, ...]:
    font = run.font
    color = font.color.rgb if font.color is not None else None
    size = font.size.pt if font.size is not None else None
    return (
        run.style.name if run.style else "",
        font.bold,
        font.italic,
        font.underline,
        font.name,
        size,
        str(color) if color else None,
    )


def _has_aux_content(document) -> bool:
    for section in document.sections:
        for part in (
            section.header,
            section.footer,
            section.first_page_header,
            section.first_page_footer,
            section.even_page_header,
            section.even_page_footer,
        ):
            if part.tables or any(paragraph.text.strip() for paragraph in part.paragraphs):
                return True
    return any("footnotes" in str(part.partname) for part in document.part.package.parts)


def _apply_docx_tracked(source: Path, candidate: bytes, target: Path, source_sha: str) -> None:
    from io import BytesIO

    from docx import Document
    from docx_revisions import RevisionDocument, RevisionParagraph

    source_doc = RevisionDocument(str(source))
    if source_doc.document.tables:
        raise ApplyError("E_DOCX_TABLE_UNSUPPORTED", "DOCX tables are not supported by the Track Changes adapter")
    candidate_doc = Document(BytesIO(candidate))
    if candidate_doc.tables:
        raise ApplyError("E_DOCX_TABLE_UNSUPPORTED", "DOCX tables are not supported by the Track Changes adapter")
    if _has_aux_content(source_doc.document) or _has_aux_content(candidate_doc):
        raise ApplyError("E_DOCX_STRUCTURE", "headers, footers, or footnotes are not supported")
    source_texts = [paragraph.text for paragraph in source_doc.paragraphs]
    candidate_texts = [paragraph.text for paragraph in candidate_doc.paragraphs]
    if len(source_texts) != len(candidate_texts):
        raise ApplyError("E_DOCX_STRUCTURE", "paragraph structure changed; Track Changes would be ambiguous")
    for index, (before, after) in enumerate(zip(source_texts, candidate_texts, strict=True)):
        if before == after:
            continue
        source_paragraph = source_doc.paragraphs[index]
        if source_paragraph._p.xpath(
            ".//w:hyperlink | .//w:fldSimple | .//w:fldChar | .//w:instrText | .//w:sdt | "
            ".//w:bookmarkStart | .//w:bookmarkEnd | .//w:commentRangeStart | .//w:commentRangeEnd | "
            ".//w:commentReference | .//w:footnoteReference | .//w:endnoteReference | .//w:drawing | "
            ".//w:pict | .//w:smartTag | .//w:customXml | .//w:r/w:tab | .//w:br | .//w:cr | "
            ".//w:sym | .//w:noBreakHyphen | .//w:object | .//w:txbxContent | "
            ".//w:ins | .//w:del | .//w:moveFrom | .//w:moveTo"
        ):
            raise ApplyError("E_DOCX_STRUCTURE", "paragraph contains complex fields, bookmarks, or revisions")
        if len({_run_fingerprint(run) for run in source_paragraph.runs}) > 1:
            raise ApplyError("E_DOCX_STRUCTURE", "paragraph runs have mixed formatting")
        source_run = source_paragraph.runs[0] if source_paragraph.runs else None
        style = source_run.style if source_run else None
        paragraph = RevisionParagraph.from_paragraph(source_paragraph)
        if before:
            paragraph.add_tracked_deletion(0, len(before), author="Doc-Harness")
        if after:
            insertion = paragraph.add_tracked_insertion(after, style=style, author="Doc-Harness")
            if source_run is not None and source_run._r.rPr is not None:
                for inserted_run in insertion.runs:
                    if inserted_run._r.rPr is None:
                        inserted_run._r.insert(0, copy.deepcopy(source_run._r.rPr))
                    else:
                        inserted_run._r.replace(inserted_run._r.rPr, copy.deepcopy(source_run._r.rPr))
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(suffix=".docx", dir=target.parent)
    os.close(fd)
    try:
        source_doc.save(temporary)
        if _sha_file(source) != source_sha:
            raise ApplyError("E_SOURCE_MUTATED", "source changed during DOCX apply")
        check = RevisionDocument(temporary)
        check.accept_all()
        accepted = "\n".join(paragraph.text for paragraph in check.paragraphs)
        if accepted != "\n".join(candidate_texts):
            raise ApplyError("E_WRITE_FAILED", "accepted DOCX text does not match the candidate")
        os.replace(temporary, target)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(temporary)
        raise


def _format_group(suffix: str) -> str:
    return {".markdown": ".md", ".text": ".txt", ".htm": ".html"}.get(suffix, suffix)


def _backup_path(source: Path, stamp: str) -> Path:
    safe_stamp = stamp.replace(":", "").replace("+", "_")
    candidate = source.with_name(f"{source.stem}.bak-{safe_stamp}{source.suffix}")
    index = 1
    while candidate.exists():
        candidate = source.with_name(f"{source.stem}.bak-{safe_stamp}-{index}{source.suffix}")
        index += 1
    return candidate


def atomic_write(path: Path, data: bytes, *, preserve_from: Path | None = None) -> None:
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        if preserve_from is not None:
            source_stat = preserve_from.stat()
            os.chmod(temporary, stat.S_IMODE(source_stat.st_mode))
            if hasattr(os, "chown"):
                with contextlib.suppress(OSError):
                    os.chown(temporary, source_stat.st_uid, source_stat.st_gid)
            listxattr = getattr(os, "listxattr", None)
            getxattr = getattr(os, "getxattr", None)
            setxattr = getattr(os, "setxattr", None)
            if listxattr and getxattr and setxattr:
                for name in listxattr(preserve_from):
                    with contextlib.suppress(OSError):
                        setxattr(temporary, name, getxattr(preserve_from, name))
        os.replace(temporary, path)
        if hasattr(os, "O_DIRECTORY"):
            with contextlib.suppress(OSError):
                dir_fd = os.open(path.parent, os.O_DIRECTORY)
                try:
                    os.fsync(dir_fd)
                finally:
                    os.close(dir_fd)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(temporary)
        raise


def apply_rewrite(
    source_path: str | Path,
    result: RewriteResult,
    signoff: SignoffRecord,
    *,
    output: str | Path | None = None,
    in_place: bool = False,
) -> ApplyResult:
    source_path = Path(source_path)
    ensure_supported(source_path)
    if result.verification.blocked:
        raise ApplyError(
            "E_APPLY_BLOCKED",
            "the draft is blocked by rewrite verification",
            {"reasons": result.verification.reasons},
        )
    source_sha, (source_text, _) = _sha_file(source_path), extract(source_path)
    source_text_sha = _sha_bytes(source_text.encode("utf-8"))
    if signoff.source_sha256 != source_text_sha:
        raise ApplyError(
            "E_SIGNOFF_SOURCE_MISMATCH",
            "sign-off was created for a different source",
            {"source": source_text_sha, "signoff_source": signoff.source_sha256},
        )
    if result.draft.source_sha256 != source_text_sha:
        raise ApplyError(
            "E_SOURCE_MISMATCH",
            "the draft was verified against a different source",
            {"source": source_sha, "draft_source": result.draft.source_sha256},
        )
    applied_at = _now()
    _check_signoff(signoff, result)
    suffix = source_path.suffix.lower()
    if suffix == ".docx" and in_place:
        raise ApplyError("E_DOCX_IN_PLACE", "DOCX Track Changes writes a copy, not the source")
    if _format_group(result.candidate_suffix) != _format_group(suffix) and result.candidate_b64:
        raise ApplyError("E_CANDIDATE_FORMAT", "candidate format must match the source")
    if suffix in {".html", ".htm"}:
        raise ApplyError(
            "E_HTML_APPLY_PENDING",
            "HTML apply needs markup verification; no file was written",
        )
    target = (
        Path(output) if output is not None else source_path.with_name(f"{source_path.stem}.fixed{source_path.suffix}")
    )
    if in_place:
        if output is not None and target.resolve() != source_path.resolve():
            raise ApplyError("E_IN_PLACE_OUTPUT_CONFLICT", "--in-place cannot be combined with --output")
        target = source_path
    elif output is not None and target.resolve() == source_path.resolve():
        raise ApplyError("E_IN_PLACE_REQUIRED", "writing the source requires explicit --in-place")
    if _format_group(target.suffix.lower()) != _format_group(suffix):
        raise ApplyError("E_OUTPUT_SUFFIX", "output suffix must match the source format")
    if not in_place and target.exists():
        raise ApplyError("E_OUTPUT_EXISTS", f"output already exists: {target}")
    try:
        candidate_bytes = base64.b64decode(result.candidate_b64, validate=True)
    except ValueError as exc:
        raise ApplyError("E_DRAFT_TAMPERED", "candidate is not valid base64") from exc
    if not candidate_bytes:
        raise ApplyError("E_EMPTY_DRAFT", "refusing to write an empty candidate")
    if _sha_bytes(candidate_bytes) != result.candidate_sha256:
        raise ApplyError("E_DRAFT_TAMPERED", "candidate does not match its recorded hash")
    if suffix == ".docx":
        _apply_docx_tracked(source_path, candidate_bytes, target, source_sha)
        output_sha = _sha_file(target)
        record = ApplyRecord(
            record_id="AR-"
            + hashlib.sha256(
                f"{source_sha}|{result.draft.draft_sha256}|{result.candidate_sha256}|copy|{target}|{signoff.signoff_id}".encode()
            ).hexdigest()[:16],
            source_path=str(source_path),
            output_path=str(target),
            source_sha256=source_sha,
            draft_sha256=result.draft.draft_sha256,
            candidate_sha256=result.candidate_sha256,
            mode="copy",
            applied_unit_ids=list(result.draft.applied_unit_ids),
            signoff_id=signoff.signoff_id,
            applied_at=applied_at,
        )
        return ApplyResult(record=record, source_byte_unchanged=True, output_sha256=output_sha)
    write_bytes = candidate_bytes
    backup_path = ""
    if in_place:
        backup = _backup_path(source_path, applied_at)
        atomic_write(backup, source_path.read_bytes())
        if _sha_file(backup) != source_sha:
            raise ApplyError("E_BACKUP_FAILED", "source backup did not verify")
        backup_path = str(backup)
        mode = "in_place"
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        mode = "copy"
    atomic_write(target, write_bytes, preserve_from=source_path if in_place else None)
    output_sha = _sha_file(target)
    if output_sha != _sha_bytes(write_bytes):
        raise ApplyError("E_WRITE_FAILED", "written output does not match the draft")
    if mode == "copy" and _sha_file(source_path) != source_sha:
        raise ApplyError("E_SOURCE_MUTATED", "source changed during copy apply")

    record = ApplyRecord(
        record_id="AR-"
        + hashlib.sha256(
            f"{source_sha}|{result.draft.draft_sha256}|{result.candidate_sha256}|{mode}|{target}|{signoff.signoff_id}".encode()
        ).hexdigest()[:16],
        source_path=str(source_path),
        output_path=str(target),
        source_sha256=source_sha,
        draft_sha256=result.draft.draft_sha256,
        candidate_sha256=result.candidate_sha256,
        mode=cast(ApplyMode, mode),
        applied_unit_ids=list(result.draft.applied_unit_ids),
        signoff_id=signoff.signoff_id,
        backup_path=backup_path,
        applied_at=applied_at,
    )
    return ApplyResult(
        record=record,
        source_byte_unchanged=mode == "copy",
        output_sha256=output_sha,
    )
