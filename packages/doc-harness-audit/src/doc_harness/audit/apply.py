"""Gated apply: a verified draft plus a signed record can write a copy."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from doc_harness.contracts import (
    ApplyMode,
    ApplyRecord,
    ApplyResult,
    DocHarnessError,
    RewriteResult,
    SignoffRecord,
)

from .ingest.formats import ensure_supported


class ApplyError(DocHarnessError):
    """Raised when an apply is blocked by policy or an invalid sign-off."""


def _sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha_file(path: Path) -> str:
    return _sha_bytes(path.read_bytes())


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _check_signoff(signoff: SignoffRecord, result: RewriteResult, now: str) -> None:
    if signoff.decision != "approved":
        raise ApplyError("E_SIGNOFF_REJECTED", "sign-off record is not approved")
    if signoff.draft_sha256 != result.draft.draft_sha256:
        raise ApplyError(
            "E_SIGNOFF_MISMATCH",
            "sign-off does not match the verified draft",
            {"signoff_draft": signoff.draft_sha256, "draft": result.draft.draft_sha256},
        )
    if signoff.expires_at:
        try:
            expires = datetime.fromisoformat(signoff.expires_at)
            current = datetime.fromisoformat(now)
        except ValueError as exc:
            raise ApplyError("E_SIGNOFF_INVALID", "sign-off expiry is not RFC 3339") from exc
        if current > expires:
            raise ApplyError("E_SIGNOFF_EXPIRED", "sign-off has expired")


def _backup_path(source: Path, stamp: str) -> Path:
    safe_stamp = stamp.replace(":", "").replace("+", "_")
    candidate = source.with_name(f"{source.stem}.bak-{safe_stamp}{source.suffix}")
    index = 1
    while candidate.exists():
        candidate = source.with_name(f"{source.stem}.bak-{safe_stamp}-{index}{source.suffix}")
        index += 1
    return candidate


def apply_rewrite(
    source_path: str | Path,
    result: RewriteResult,
    signoff: SignoffRecord,
    *,
    output: str | Path | None = None,
    in_place: bool = False,
    now: str | None = None,
) -> ApplyResult:
    source_path = Path(source_path)
    ensure_supported(source_path)
    if result.verification.blocked:
        raise ApplyError(
            "E_APPLY_BLOCKED",
            "the draft is blocked by rewrite verification",
            {"reasons": result.verification.reasons},
        )
    applied_at = now or _now()
    _check_signoff(signoff, result, applied_at)

    suffix = source_path.suffix.lower()
    if suffix == ".docx":
        raise ApplyError(
            "E_DOCX_TRACK_CHANGES_PENDING",
            "DOCX apply requires the Track Changes adapter (tracked separately); no file was written",
        )

    target = (
        Path(output) if output is not None else source_path.with_name(f"{source_path.stem}.fixed{source_path.suffix}")
    )
    source_sha = _sha_file(source_path)
    draft_bytes = result.draft.text.encode("utf-8")
    if not draft_bytes:
        raise ApplyError("E_EMPTY_DRAFT", "refusing to write an empty draft")
    if _sha_bytes(draft_bytes) != result.draft.draft_sha256:
        raise ApplyError("E_DRAFT_TAMPERED", "draft text does not match its recorded hash")

    actual_in_place = in_place or target.resolve() == source_path.resolve()
    backup_path = ""
    if actual_in_place:
        target = source_path
        backup = _backup_path(source_path, applied_at)
        backup.write_bytes(source_path.read_bytes())
        if _sha_file(backup) != source_sha:
            raise ApplyError("E_BACKUP_FAILED", "source backup did not verify")
        backup_path = str(backup)
        mode = "in_place"
    else:
        if target.exists():
            raise ApplyError("E_OUTPUT_EXISTS", f"output already exists: {target}")
        target.parent.mkdir(parents=True, exist_ok=True)
        mode = "copy"

    target.write_bytes(draft_bytes)
    output_sha = _sha_file(target)
    if output_sha != _sha_bytes(draft_bytes):
        raise ApplyError("E_WRITE_FAILED", "written output does not match the draft")
    if mode == "copy" and _sha_file(source_path) != source_sha:
        raise ApplyError("E_SOURCE_MUTATED", "source changed during copy apply")

    record = ApplyRecord(
        record_id="AR-"
        + hashlib.sha256(
            f"{source_sha}|{result.draft.draft_sha256}|{mode}|{target}|{signoff.signoff_id}".encode()
        ).hexdigest()[:16],
        source_path=str(source_path),
        output_path=str(target),
        source_sha256=source_sha,
        draft_sha256=result.draft.draft_sha256,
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
