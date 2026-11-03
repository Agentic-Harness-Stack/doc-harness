from __future__ import annotations

import json
import zipfile
from pathlib import Path

from scripts.check_licenses import (
    PUBLIC_MANIFEST,
    check_artifact,
    check_license_text,
    check_manifest,
    check_private_untracked,
    check_vendor_notice,
)


def test_public_manifest_has_license_and_provenance():
    assert check_manifest(PUBLIC_MANIFEST) == []


def test_public_manifest_rejects_missing_provenance(tmp_path: Path):
    manifest = json.loads(PUBLIC_MANIFEST.read_text(encoding="utf-8"))
    del manifest["cases"][0]["provenance"]
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    findings = check_manifest(path)
    assert any("missing provenance" in finding for finding in findings)


def test_vendor_notice_marks_pending_license(tmp_path: Path):
    notice = tmp_path / "NOTICE.md"
    notice.write_text("License status: pending\n", encoding="utf-8")
    assert check_vendor_notice(notice)

    notice.write_text("Licensed under Apache-2.0. See LICENSE.\n", encoding="utf-8")
    assert check_vendor_notice(notice) == []


def test_license_text_detects_strong_copyleft_only():
    assert check_license_text("pkg", ["MIT"]) == []
    assert check_license_text("pkg", ["BSD-3-Clause"]) == []
    assert check_license_text("pkg", ["GPL-3.0-only"])
    assert check_license_text("pkg", ["AGPL-3.0-only"])


def _write_wheel(path: Path, metadata: str, notice: str | None) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("doc_harness-0.1.0.dist-info/METADATA", metadata)
        if notice is not None:
            archive.writestr("doc_harness/audit/_vendor/tech_deai/NOTICE.md", notice)


def test_audit_wheel_requires_vendored_notice(tmp_path: Path):
    wheel = tmp_path / "doc_harness_audit-0.1.0-py3-none-any.whl"
    metadata = "Metadata-Version: 2.1\nName: doc-harness-audit\nLicense: Apache-2.0\n\n"
    _write_wheel(wheel, metadata, "Licensed under Apache-2.0.\n")
    assert check_artifact(wheel) == []

    _write_wheel(wheel, metadata, None)
    assert any("missing vendored" in finding for finding in check_artifact(wheel))

    _write_wheel(wheel, "Metadata-Version: 2.1\nName: doc-harness-audit\nLicense: GPL-3.0\n\n", "Apache-2.0")
    assert any("strong copyleft" in finding for finding in check_artifact(wheel))


def test_private_benchmark_stays_untracked():
    assert check_private_untracked() == []
