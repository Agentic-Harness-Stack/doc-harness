"""R1 canary: tracked trust material must be public-only."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRUST_DIRS = (ROOT / "root", ROOT / "keys")


def test_tracked_trust_material_has_no_private_keys() -> None:
    for directory in TRUST_DIRS:
        for path in directory.rglob("*"):
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            assert "BEGIN PRIVATE KEY" not in text, path
            assert "BEGIN RSA PRIVATE KEY" not in text, path
            assert "BEGIN EC PRIVATE KEY" not in text, path
