#!/usr/bin/env python3
"""Smoke-test the installed CLI summary under a legacy code page."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe", default=None, help="optional console executable; default uses python -m")
    args = ap.parse_args()
    command = [args.exe] if args.exe else [sys.executable, "-m", "doc_harness.audit.cli"]
    env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
    proc = subprocess.run(
        [
            *command,
            "audit",
            str(ROOT / "examples/quickstart/sample.md"),
            "--genre",
            "proposal",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    output = proc.stdout + proc.stderr
    if proc.returncode != 5:
        print(f"expected exit 5 (fail + sign-off), got {proc.returncode}")
        print(output)
        return 1
    if "FAIL" not in proc.stdout:
        print("expected FAIL summary")
        print(output)
        return 1
    if "不可执行" not in proc.stdout:
        print("expected Chinese summary")
        print(output)
        return 1
    if "UnicodeEncodeError" in output:
        print("UnicodeEncodeError leaked into output")
        print(output)
        return 1
    print("cli smoke ok (cp1252, exit 5, Chinese summary)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
