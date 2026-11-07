"""Gated apply: a verified draft plus an authenticated sign-off can write a copy."""

from __future__ import annotations

import contextlib
import difflib
import hashlib
import hmac
import json
import os
import re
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
SIGNOFF_ALGORITHM = "hmac-sha256"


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
            f"{principal}|{draft_sha256}|{decision}|{expires_at}|{signed_at or _now()}".encode()
        ).hexdigest()[:16],
        principal=principal,
        decision=decision,
        draft_sha256=draft_sha256,
        source_sha256=source_sha256,
        verification_sha256=verification_sha256,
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
    if signoff.draft_sha256 != result.draft.draft_sha256:
        raise ApplyError(
            "E_SIGNOFF_MISMATCH",
            "sign-off does not match the verified draft",
            {"signoff_draft": signoff.draft_sha256, "draft": result.draft.draft_sha256},
        )


def _map_offset(matcher: difflib.SequenceMatcher[str], raw: str, offset: int) -> int:
    for tag, i1, i2, j1, _j2 in matcher.get_opcodes():
        if i1 <= offset <= i2 and tag == "equal":
            return j1 + (offset - i1)
        if i1 <= offset <= i2:
            return j1
    return len(raw)


def _render_preserving(source_path: Path, result: RewriteResult, source_text: str) -> bytes:
    raw_bytes = source_path.read_bytes()
    has_bom = raw_bytes.startswith(b"\xef\xbb\xbf")
    try:
        raw = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ApplyError("E_APPLY_ENCODING", "source is not valid UTF-8") from exc
    applied = set(result.draft.applied_unit_ids)
    matcher = difflib.SequenceMatcher(None, source_text, raw, autojunk=False)
    for unit in sorted(result.plan.units, key=lambda item: (item.start, item.end), reverse=True):
        if unit.unit_id not in applied:
            continue
        if not unit.original:
            start = _map_offset(matcher, raw, unit.start)
            if raw.startswith(unit.replacement, start):
                continue
        start = _map_offset(matcher, raw, unit.start)
        end = _map_offset(matcher, raw, unit.end)
        if unit.original and "".join(raw[start:end].split()) != "".join(unit.original.split()):
            found = raw.find(unit.original, start)
            if found < 0:
                raise ApplyError("E_APPLY_MAPPING", f"rewrite unit {unit.unit_id} does not map onto the raw source")
            start, end = found, found + len(unit.original)
        raw = raw[:start] + unit.replacement + raw[end:]
    return raw.encode("utf-8-sig" if has_bom else "utf-8")


def _normalized(text: str) -> str:
    return "\n".join(re.sub(r"^\s*(?:#{1,6}|[-*+>]|\d+\.)\s*", "", line).replace(" ", "") for line in text.splitlines())


def _verify_rendered(data: bytes, source_path: Path, expected_text: str) -> None:
    fd, temporary = tempfile.mkstemp(suffix=source_path.suffix, dir=source_path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        rendered, _ = extract(temporary)
        if _normalized(rendered) != _normalized(expected_text):
            raise ApplyError("E_APPLY_MAPPING", "rendered source does not match the signed draft")
    finally:
        with contextlib.suppress(OSError):
            os.unlink(temporary)


def _format_group(suffix: str) -> str:
    return {
        ".markdown": ".md",
        ".text": ".txt",
        ".htm": ".html",
    }.get(suffix, suffix)


def _backup_path(source: Path, stamp: str) -> Path:
    safe_stamp = stamp.replace(":", "").replace("+", "_")
    candidate = source.with_name(f"{source.stem}.bak-{safe_stamp}{source.suffix}")
    index = 1
    while candidate.exists():
        candidate = source.with_name(f"{source.stem}.bak-{safe_stamp}-{index}{source.suffix}")
        index += 1
    return candidate


def atomic_write(path: Path, data: bytes, mode: int | None = None) -> None:
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        if mode is not None:
            os.chmod(temporary, mode)
        os.replace(temporary, path)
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
    if suffix in {".html", ".htm"}:
        raise ApplyError(
            "E_HTML_APPLY_PENDING",
            "HTML apply needs a markup-preserving writer; no file was written",
        )
    if suffix == ".docx":
        raise ApplyError(
            "E_DOCX_TRACK_CHANGES_PENDING",
            "DOCX apply requires the Track Changes adapter (tracked separately); no file was written",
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
    draft_bytes = result.draft.text.encode("utf-8")
    if not draft_bytes:
        raise ApplyError("E_EMPTY_DRAFT", "refusing to write an empty draft")
    if _sha_bytes(draft_bytes) != result.draft.draft_sha256:
        raise ApplyError("E_DRAFT_TAMPERED", "draft text does not match its recorded hash")
    write_bytes = (
        _render_preserving(source_path, result, source_text)
        if suffix in {".md", ".markdown", ".txt", ".text"}
        else draft_bytes
    )
    if suffix in {".md", ".markdown", ".txt", ".text"}:
        _verify_rendered(write_bytes, source_path, result.draft.text)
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
    atomic_write(target, write_bytes, stat.S_IMODE(source_path.stat().st_mode) if in_place else None)
    output_sha = _sha_file(target)
    if output_sha != _sha_bytes(write_bytes):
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
