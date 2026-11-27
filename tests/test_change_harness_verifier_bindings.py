"""R1 canary: signed policy verifier digests must match the public keys."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _digests(path: Path) -> set[str]:
    raw = path.read_bytes()
    lf = raw.replace(b"\r\n", b"\n")
    values = {raw, lf, lf.lstrip(b"\xef\xbb\xbf")}
    return {"sha256:" + hashlib.sha256(value).hexdigest() for value in values}


def test_evidence_and_permit_digests_bind_the_public_keys() -> None:
    policy = json.loads((ROOT / "root" / "lightweight-policy.json").read_text())
    for role in ("evidence", "permit"):
        entry = policy[role]
        path = ROOT / entry["public_key"]
        assert path.is_file(), role
        assert entry["digest"] in _digests(path), role
