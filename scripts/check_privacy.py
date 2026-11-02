#!/usr/bin/env python3
"""Fail if tracked files contain private paths, secrets, or prohibited fixtures."""

from __future__ import annotations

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


def tracked_files() -> list[Path]:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    return [ROOT / p for p in out.decode("utf-8", "ignore").split("\0") if p]


def main() -> int:
    findings: list[str] = []
    for path in tracked_files():
        rel = path.relative_to(ROOT).as_posix()
        for rx in FORBIDDEN_PATH:
            if rx.search(rel):
                findings.append(f"{rel}: forbidden path")
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for rx in SECRET_PATTERNS:
            if rx.search(text):
                findings.append(f"{rel}: possible secret ({rx.pattern})")
        for rx in ABSOLUTE_PATH_PATTERNS:
            if rx.search(text):
                findings.append(f"{rel}: absolute local path ({rx.pattern})")
    if findings:
        print("privacy check failed:")
        for f in findings:
            print("-", f)
        return 1
    print("privacy check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
