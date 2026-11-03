#!/usr/bin/env python3
"""License and provenance gate for public Doc-Harness artifacts.

Checks that:
- the vendored ``tech_deai`` package carries the relicensing NOTICE;
- every public benchmark case has an SPDX license and provenance;
- ``benchmark/private`` stays untracked;
- built wheels/sdists declare no strong-copyleft (GPL/AGPL/SSPL) license;
- the audit wheel/sdist ships the vendored NOTICE;
- the runtime dependency closure has no strong-copyleft license metadata.

The gate targets public artifacts. Private-only benchmark data is intentionally
out of scope and is never read by this script.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tarfile
import zipfile
from email.message import Message
from email.parser import Parser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENDOR_NOTICE = ROOT / "packages/doc-harness-audit/src/doc_harness/audit/_vendor/tech_deai/NOTICE.md"
PUBLIC_MANIFEST = ROOT / "benchmark/public/manifest.json"
VENDOR_NOTICE_SUFFIX = "doc_harness/audit/_vendor/tech_deai/NOTICE.md"

STRONG_COPYLEFT = re.compile(
    r"\b(?:A?GPL(?:-[0-9.]+)?|GNU (?:Affero )?General Public License|SSPL|"
    r"Server Side Public License|Business Source License|BUSL|Commons Clause)\b",
    re.IGNORECASE,
)
WEAK_COPYLEFT = re.compile(r"\b(?:LGPL|Lesser General Public License|MPL|Mozilla Public License|EPL)\b", re.IGNORECASE)
SPDX = re.compile(r"^[A-Za-z0-9.+-]+$")
REQUIRED_PROVENANCE = ("source", "author", "created", "notes")
ALLOWED_SOURCES = {"synthetic", "human", "ai_draft_human_edited", "licensed_third_party"}
RUNTIME_ROOTS = ("doc-harness-audit", "doc-harness-contracts")


def _label(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def _read_metadata(text: str) -> Message:
    return Parser().parsestr(text)


def _license_values(meta: Message) -> list[str]:
    values = [meta.get("License-Expression") or "", meta.get("License") or ""]
    values.extend(c for c in (meta.get_all("Classifier") or []) if c.startswith("License ::"))
    return [value.strip() for value in values if value.strip()]


def check_license_text(label: str, values: list[str]) -> list[str]:
    findings: list[str] = []
    for value in values:
        if STRONG_COPYLEFT.search(value):
            findings.append(f"{label}: strong copyleft license marker: {value}")
        elif WEAK_COPYLEFT.search(value):
            print(f"warning: {label}: weak copyleft / file-level license: {value}", file=sys.stderr)
    return findings


def check_vendor_notice(path: Path = VENDOR_NOTICE) -> list[str]:
    findings: list[str] = []
    if not path.exists():
        return [f"{_label(path)}: missing vendored NOTICE"]
    text = " ".join(path.read_text(encoding="utf-8", errors="ignore").lower().split())
    for stale in ("no explicit license", "license-pending", "license pending", "license status: tbd"):
        if stale in text:
            findings.append(f"{_label(path)}: stale license marker: {stale!r}")
    if "apache-2.0" not in text and "apache license" not in text:
        findings.append(f"{_label(path)}: does not declare Apache-2.0")
    return findings


def check_manifest(manifest_path: Path = PUBLIC_MANIFEST) -> list[str]:
    if not manifest_path.exists():
        return [f"{_label(manifest_path)}: missing public manifest"]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    findings: list[str] = []
    if not str(manifest.get("license", "")).strip():
        findings.append("public manifest: missing top-level license")
    cases = manifest.get("cases")
    if not isinstance(cases, list) or not cases:
        return ["public manifest: cases must be a non-empty list"]
    seen: set[str] = set()
    for index, case in enumerate(cases):
        label = case.get("doc_id", f"cases[{index}]") if isinstance(case, dict) else f"cases[{index}]"
        if not isinstance(case, dict):
            findings.append(f"{label}: case must be an object")
            continue
        if case.get("doc_id") in seen:
            findings.append(f"{label}: duplicate doc_id")
        seen.add(str(case.get("doc_id")))
        if case.get("split") != "public":
            findings.append(f"{label}: public manifest case must use split=public")
        license_id = str(case.get("license", "")).strip()
        if not license_id:
            findings.append(f"{label}: missing license")
        elif not SPDX.match(license_id):
            findings.append(f"{label}: license is not a single SPDX identifier: {license_id!r}")
        provenance = case.get("provenance")
        if not isinstance(provenance, dict):
            findings.append(f"{label}: missing provenance object")
            continue
        for field in REQUIRED_PROVENANCE:
            if not str(provenance.get(field, "")).strip():
                findings.append(f"{label}: provenance missing {field}")
        if provenance.get("source") not in ALLOWED_SOURCES:
            findings.append(f"{label}: provenance.source must be one of {sorted(ALLOWED_SOURCES)}")
        path = str(case.get("path", ""))
        if Path(path).is_absolute() or ".." in Path(path).parts:
            findings.append(f"{label}: path must be repository-relative")
        if path.startswith("benchmark/private/"):
            findings.append(f"{label}: public case references benchmark/private/")
    return findings


def check_private_untracked() -> list[str]:
    findings: list[str] = []
    result = subprocess.run(
        ["git", "ls-files", "benchmark/private"], cwd=ROOT, capture_output=True, text=True, check=False
    )
    if result.returncode != 0:
        return ["git ls-files benchmark/private failed"]
    if result.stdout.strip():
        findings.append("benchmark/private is tracked; it must stay local and gitignored")
    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8", errors="ignore")
    if "benchmark/private/" not in ignore:
        findings.append(".gitignore: missing benchmark/private/")
    return findings


def _wheel_files(path: Path) -> tuple[list[str], str]:
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        metadata = next((name for name in names if name.endswith(".dist-info/METADATA")), None)
        text = archive.read(metadata).decode("utf-8", "ignore") if metadata else ""
    return names, text


def _sdist_files(path: Path) -> tuple[list[str], str]:
    with tarfile.open(path) as archive:
        names = archive.getnames()
        member = next((name for name in names if name.endswith("/PKG-INFO")), None)
        text = ""
        if member:
            extracted = archive.extractfile(member)
            text = extracted.read().decode("utf-8", "ignore") if extracted else ""
    return names, text


def check_artifact(path: Path) -> list[str]:
    if path.suffix == ".whl":
        names, metadata_text = _wheel_files(path)
    elif path.name.endswith(".tar.gz"):
        names, metadata_text = _sdist_files(path)
    else:
        return []
    label = path.name
    findings = check_license_text(label, _license_values(_read_metadata(metadata_text)))
    normalized = [name.replace("\\", "/") for name in names]
    if any("/benchmark/private/" in f"/{name}" for name in normalized):
        findings.append(f"{label}: contains benchmark/private data")
    if "doc-harness-audit" in label.replace("_", "-"):
        if not any(name.endswith(VENDOR_NOTICE_SUFFIX) for name in normalized):
            findings.append(f"{label}: missing vendored tech_deai NOTICE.md")
        else:
            notice_name = next(name for name in normalized if name.endswith(VENDOR_NOTICE_SUFFIX))
            if path.suffix == ".whl":
                with zipfile.ZipFile(path) as archive:
                    notice = archive.read(notice_name).decode("utf-8", "ignore")
            else:
                with tarfile.open(path) as archive:
                    member = archive.extractfile(notice_name)
                    notice = member.read().decode("utf-8", "ignore") if member else ""
            findings.extend(check_license_text(f"{label}:NOTICE", [notice]))
            lowered = notice.lower()
            if "apache-2.0" not in lowered and "apache license" not in lowered:
                findings.append(f"{label}: vendored NOTICE does not declare Apache-2.0")
    return findings


def _requirement_name(line: str) -> str | None:
    if "extra ==" in line:
        return None
    match = re.match(r"\s*([A-Za-z0-9_.-]+)", line)
    return match.group(1) if match else None


def dependency_closure(
    roots: tuple[str, ...] = RUNTIME_ROOTS, *, require_roots: bool = False
) -> tuple[list[str], list[str]]:
    try:
        import importlib.metadata as metadata
    except ImportError:  # pragma: no cover - Python 3.11 always has it
        return [], ["importlib.metadata unavailable"]
    findings: list[str] = []
    queue = list(roots)
    seen: set[str] = set()
    checked: list[str] = []
    while queue:
        name = queue.pop(0)
        if name.lower() in seen:
            continue
        seen.add(name.lower())
        try:
            dist = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            if require_roots and name in roots:
                findings.append(f"dependency {name}: not installed; run uv sync before the license gate")
            continue
        checked.append(name)
        values = _license_values(dist.metadata)
        findings.extend(check_license_text(f"dependency {name}", values))
        for requirement in dist.requires or []:
            child = _requirement_name(requirement)
            if child:
                queue.append(child)
    return checked, findings


def artifact_paths(dist: Path | None) -> list[Path]:
    if dist is None or not dist.exists():
        return []
    return sorted(path for path in dist.iterdir() if path.suffix == ".whl" or path.name.endswith(".tar.gz"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, default=ROOT / "dist", help="directory containing wheels/sdists")
    parser.add_argument("--require-deps", action="store_true", help="fail when runtime dependencies are not installed")
    parser.add_argument("--skip-deps", action="store_true", help="skip runtime dependency closure check")
    args = parser.parse_args(argv)

    findings = check_vendor_notice()
    findings.extend(check_manifest())
    findings.extend(check_private_untracked())

    artifacts = artifact_paths(args.dist)
    if artifacts:
        for artifact in artifacts:
            findings.extend(check_artifact(artifact))
    else:
        print(f"warning: no wheels/sdists found under {args.dist}", file=sys.stderr)

    if not args.skip_deps:
        checked, dependency_findings = dependency_closure(require_roots=args.require_deps)
        findings.extend(dependency_findings)
        if checked:
            print(f"checked runtime dependency closure: {', '.join(sorted(checked))}")
        elif args.require_deps:
            findings.append("runtime dependency closure is empty; run uv sync before the license gate")

    if findings:
        print("license check failed:", file=sys.stderr)
        for finding in findings:
            print(f"- {finding}", file=sys.stderr)
        return 1
    print(f"license check passed ({len(artifacts)} artifact(s) inspected)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
