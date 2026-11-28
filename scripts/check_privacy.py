#!/usr/bin/env python3
"""Fail if tracked files contain private paths, secrets, or prohibited fixtures."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FORBIDDEN_PATH = [
    re.compile(r"^benchmark/private/"),
    re.compile(r"(^|/)secrets/"),
    re.compile(r"(^|/)\.env($|\.)"),
    re.compile(r"^\.coverage"),
    re.compile(r"^coverage\.xml$"),
    re.compile(r"^htmlcov/"),
    re.compile(r"\.(pem|key|p12|pfx)$", re.I),
]

SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN (RSA|OPENSSH|EC|DSA) PRIVATE KEY-----"),
]

ABSOLUTE_PATH_PATTERNS = [
    re.compile(r"/home/[A-Za-z0-9._-]+/"),
    re.compile(r"/Users/[A-Za-z0-9._-]+/"),
    re.compile(r"[A-Z]:\\\\Users\\\\", re.I),
]

TEXT_SUFFIXES = {
    ".md",
    ".py",
    ".toml",
    ".yaml",
    ".yml",
    ".json",
    ".txt",
    ".cff",
    ".ini",
    ".cfg",
    ".sh",
    ".ps1",
    ".html",
    ".css",
    ".js",
    ".ts",
}


def scan_text(text: str) -> list[str]:
    findings = []
    for rx in SECRET_PATTERNS:
        if rx.search(text):
            findings.append(f"possible secret ({rx.pattern})")
    for rx in ABSOLUTE_PATH_PATTERNS:
        if rx.search(text):
            findings.append(f"absolute local path ({rx.pattern})")
    return findings


def tracked_files() -> list[Path]:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    return [ROOT / p for p in out.decode("utf-8", "ignore").split("\0") if p]


def public_release_findings(root: Path = ROOT) -> list[str]:
    findings: list[str] = []
    vendor_notice = root / "packages/doc-harness-audit/src/doc_harness/audit/_vendor/tech_deai/NOTICE.md"
    if vendor_notice.exists():
        notice = " ".join(vendor_notice.read_text(encoding="utf-8", errors="ignore").lower().split())
        if "no explicit license" in notice or "license-pending" in notice:
            findings.append(
                "public release blocked: _vendor/tech_deai NOTICE has a stale "
                "license marker; update the NOTICE and license inventory"
            )
    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--public", action="store_true", help="apply public-release license gates")
    args = ap.parse_args(argv)

    findings: list[str] = []
    for path in tracked_files():
        rel = path.relative_to(ROOT).as_posix()
        if path.suffix.lower() == ".pem":
            try:
                pem = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                pem = ""
            if "BEGIN PUBLIC KEY" in pem and "PRIVATE KEY" not in pem:
                continue
        for rx in FORBIDDEN_PATH:
            if rx.search(rel):
                findings.append(f"{rel}: forbidden path")
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for finding in scan_text(text):
            findings.append(f"{rel}: {finding}")
    if args.public:
        findings.extend(public_release_findings())
    if findings:
        print("privacy check failed:")
        for f in findings:
            print("-", f)
        return 1
    print("privacy check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
