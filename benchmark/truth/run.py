#!/usr/bin/env python3
"""Run the 10-case truth pilot.

This is a reproducibility pilot, not a public benchmark score. It checks that the
deterministic truth report finds the expected T1/T2/T3 cases and stays quiet on
clean controls.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from doc_harness.audit import build_truth_report

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "manifest.json"


def run_case(case: dict) -> dict:
    path = ROOT / case["path"]
    report = build_truth_report(path)
    actual_checks = sorted({finding.check_id for finding in report.findings})
    actual_rules = sorted({finding.rule_id for finding in report.findings})
    expected_checks = sorted(set(case.get("expected_check_ids", [])))
    expected_rules = sorted(set(case.get("expected_rule_ids", [])))
    expected_status = case.get("expected_status", "review")
    ok = (
        actual_checks == expected_checks and actual_rules == expected_rules and report.verdict.status == expected_status
    )
    return {
        "id": case["id"],
        "path": case["path"],
        "ok": ok,
        "expected_checks": expected_checks,
        "actual_checks": actual_checks,
        "expected_rules": expected_rules,
        "actual_rules": actual_rules,
        "expected_status": expected_status,
        "actual_status": report.verdict.status,
    }


def run_pilot() -> list[dict]:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    return [run_case(case) for case in manifest["cases"]]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit JSON rows")
    args = parser.parse_args(argv)
    rows = run_pilot()
    failed = [row for row in rows if not row["ok"]]
    if args.json:
        for row in rows:
            print(json.dumps(row, ensure_ascii=False, sort_keys=True))
    else:
        print(f"truth pilot: {len(rows) - len(failed)}/{len(rows)} ok")
        for row in failed:
            print(
                f"FAIL {row['id']}: checks {row['actual_checks']} != {row['expected_checks']}; "
                f"rules {row['actual_rules']} != {row['expected_rules']}; "
                f"status {row['actual_status']} != {row['expected_status']}",
                file=sys.stderr,
            )
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
