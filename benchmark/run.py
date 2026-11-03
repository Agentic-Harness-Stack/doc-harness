#!/usr/bin/env python3
"""Run Doc-Harness benchmark suites."""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from collections import Counter
from pathlib import Path

from doc_harness.audit import audit
from doc_harness.contracts import validate_report

ROOT = Path(__file__).resolve().parents[1]
SEVERITY_ORDER = {"info": 0, "P2": 1, "P1": 2, "P0": 3}
REQUIRED_CASE_FIELDS = (
    "doc_id",
    "path",
    "split",
    "genre",
    "audience",
    "purpose",
    "known_findings",
    "provenance",
    "license",
)
REQUIRED_FINDING_FIELDS = ("id", "dimension", "severity", "expected_action")


def resolve(manifest: Path, case_path: str) -> Path:
    p = Path(case_path)
    if p.is_absolute() and p.exists():
        return p
    for base in [ROOT, Path(os.environ.get("DAE_WORKSPACE", ROOT))]:
        candidate = base / case_path
        if candidate.exists():
            return candidate
    return ROOT / case_path


def validate_manifest(manifest: dict, *, public: bool) -> list[str]:
    errors: list[str] = []
    cases = manifest.get("cases")
    if not isinstance(cases, list) or not cases:
        return ["manifest must contain a non-empty cases list"]
    seen: set[str] = set()
    for index, case in enumerate(cases):
        label = case.get("doc_id", f"cases[{index}]") if isinstance(case, dict) else f"cases[{index}]"
        if not isinstance(case, dict):
            errors.append(f"{label}: case must be an object")
            continue
        for field in REQUIRED_CASE_FIELDS:
            if field not in case:
                errors.append(f"{label}: missing {field}")
        if case.get("doc_id") in seen:
            errors.append(f"{label}: duplicate doc_id")
        seen.add(str(case.get("doc_id")))
        if not isinstance(case.get("audience"), list):
            errors.append(f"{label}: audience must be a list")
        if case.get("split") not in {"public", "dev", "test", "private"}:
            errors.append(f"{label}: split must be public/dev/test")
        path = str(case.get("path", ""))
        if Path(path).is_absolute() or ".." in Path(path).parts:
            errors.append(f"{label}: path must be repository-relative")
        if public and path.startswith("benchmark/private/"):
            errors.append(f"{label}: public manifest cannot reference benchmark/private/")
        findings = case.get("known_findings")
        if not isinstance(findings, list):
            errors.append(f"{label}: known_findings must be a list")
            continue
        for kf in findings:
            if not isinstance(kf, dict):
                errors.append(f"{label}: known finding must be an object")
                continue
            for field in REQUIRED_FINDING_FIELDS:
                if field not in kf:
                    errors.append(f"{label}: known finding missing {field}")
            if kf.get("severity") not in SEVERITY_ORDER:
                errors.append(f"{label}: unknown severity {kf.get('severity')!r}")
    return errors


def _overlap_ratio(left: dict, right: dict) -> float:
    start = max(int(left.get("start", 0)), int(right.get("start", 0)))
    end = min(int(left.get("end", 0)), int(right.get("end", 0)))
    span = int(left.get("end", 0)) - int(left.get("start", 0))
    if span <= 0 or end <= start:
        return 0.0
    return (end - start) / span


def _matches(kf: dict, issue: dict) -> bool:
    if abs(SEVERITY_ORDER.get(kf.get("severity", ""), -99) - SEVERITY_ORDER.get(issue.get("severity", ""), -99)) > 1:
        return False
    quote_hash = kf.get("quote_hash")
    if quote_hash:
        return issue.get("span", {}).get("quote_hash") == quote_hash
    span = kf.get("span")
    if isinstance(span, dict) and isinstance(span.get("start"), int) and isinstance(span.get("end"), int):
        return _overlap_ratio(span, issue.get("span") or {}) >= 0.5
    family = kf.get("rule_family")
    if family:
        if issue.get("dimension") != str(family).split(".", 1)[0]:
            return False
        rule_id = kf.get("rule_id")
        return not rule_id or issue.get("rule_id") == rule_id
    return issue.get("dimension") == kf.get("dimension")


def _emit(rows: list[dict], fmt: str) -> None:
    if fmt == "jsonl":
        for row in rows:
            print(json.dumps(row, ensure_ascii=False, sort_keys=True))
        return
    if fmt == "csv":
        fields = (
            list(rows[0])
            if rows
            else [
                "doc_id",
                "split",
                "genre",
                "verdict",
                "issues",
                "l3",
                "expected",
                "found",
                "deferred",
                "chars",
            ]
        )
        writer = csv.DictWriter(sys.stdout, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
        return
    print("| doc_id | split | genre | verdict | issues | L3 | expected/found | deferred |")
    print("|---|---|---|---|---:|---:|---:|---:|")
    for row in rows:
        denom = row["expected"] - row["deferred"]
        print(
            f"| {row['doc_id']} | {row['split']} | {row['genre']} | {row['verdict']} | "
            f"{row['issues']} | {row['l3']} | {row['found']}/{denom} | {row['deferred']} |"
        )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--private", action="store_true", help="run benchmark/private/manifest.local.json")
    ap.add_argument("--split", choices=["public", "dev", "test", "private"], help="only run cases in this split")
    ap.add_argument("--format", choices=["table", "jsonl", "csv"], default="table", help="output format")
    args = ap.parse_args()

    manifest_path = ROOT / "benchmark" / ("private/manifest.local.json" if args.private else "public/manifest.json")
    if not manifest_path.exists():
        print(f"manifest not found: {manifest_path}", file=sys.stderr)
        return 2
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest_errors = validate_manifest(manifest, public=not args.private)
    if manifest_errors:
        print("manifest validation failed:", file=sys.stderr)
        for error in manifest_errors:
            print(f"- {error}", file=sys.stderr)
        return 2
    cases = [case for case in manifest["cases"] if args.split is None or case["split"] == args.split]
    out_dir = ROOT / "benchmark" / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)

    rows, errors = [], []
    succeeded: set[str] = set()
    for case in cases:
        path = resolve(manifest_path, case["path"])
        if not path.exists():
            errors.append(f"{case['doc_id']}: missing {path}")
            continue
        try:
            report = audit(
                path,
                genre=case.get("genre", "auto"),
                audience=case.get("audience", []),
                purpose=case.get("purpose", "unknown"),
            )
            validate_report(report)
        except Exception as exc:
            errors.append(f"{case['doc_id']}: {exc}")
            continue
        (out_dir / f"{case['doc_id']}.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        succeeded.add(case["doc_id"])
        found = deferred = 0
        for kf in case.get("known_findings", []):
            if kf.get("requires_llm"):
                deferred += 1
                continue
            if any(_matches(kf, issue) for issue in report["issues"]):
                found += 1
        rows.append(
            {
                "doc_id": case["doc_id"],
                "split": case["split"],
                "genre": report["document"]["genre"],
                "verdict": report["verdict"]["status"],
                "issues": len(report["issues"]),
                "l3": len(report["l3_proposals"]),
                "expected": len(case.get("known_findings", [])),
                "found": found,
                "deferred": deferred,
                "chars": report["document"]["chars"],
            }
        )

    _emit(rows, args.format)
    summary_stream = sys.stdout if args.format == "table" else sys.stderr
    print(file=summary_stream)
    print(f"cases: {len(rows)}/{len(cases)} ok", file=summary_stream)
    pilot_cases = [case for case in cases if case.get("pilot")]
    if pilot_cases:
        pilot_ok = sum(1 for case in pilot_cases if case["doc_id"] in succeeded)
        print(f"pilot: {pilot_ok}/{len(pilot_cases)} ok", file=summary_stream)
    print("verdict counts:", dict(Counter(row["verdict"] for row in rows)), file=summary_stream)
    if errors:
        print("\nerrors:", file=sys.stderr)
        for error in errors:
            print("-", error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
