#!/usr/bin/env python3
"""Run Doc-Harness benchmark suites."""

from __future__ import annotations

import argparse
import json
import os
from collections import Counter
from pathlib import Path

from doc_harness.audit import audit
from doc_harness.contracts import validate_report

ROOT = Path(__file__).resolve().parents[1]


def resolve(manifest: Path, case_path: str) -> Path:
    p = Path(case_path)
    if p.is_absolute() and p.exists():
        return p
    for base in [ROOT, Path(os.environ.get("DAE_WORKSPACE", ROOT))]:
        candidate = base / case_path
        if candidate.exists():
            return candidate
    return ROOT / case_path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--private", action="store_true", help="run benchmark/private/manifest.local.json")
    args = ap.parse_args()

    manifest_path = ROOT / "benchmark" / ("private/manifest.local.json" if args.private else "public/manifest.json")
    if not manifest_path.exists():
        print(f"manifest not found: {manifest_path}")
        return 2
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    out_dir = ROOT / "benchmark" / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)

    rows, errors = [], []
    for case in manifest["cases"]:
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
        found = deferred = 0
        for kf in case.get("known_findings", []):
            if kf.get("requires_llm"):
                deferred += 1
                continue
            if any(
                i["dimension"] == kf.get("dimension") and i["severity"] == kf.get("severity") for i in report["issues"]
            ):
                found += 1
        rows.append(
            {
                "doc_id": case["doc_id"],
                "genre": report["document"]["genre"],
                "verdict": report["verdict"]["status"],
                "issues": len(report["issues"]),
                "l3": len(report["l3_proposals"]),
                "expected": len(case.get("known_findings", [])),
                "found": found,
                "deferred": deferred,
            }
        )

    print("| doc_id | genre | verdict | issues | L3 | expected/found | deferred |")
    print("|---|---|---|---:|---:|---:|---:|")
    for r in rows:
        denom = r["expected"] - r["deferred"]
        print(
            f"| {r['doc_id']} | {r['genre']} | {r['verdict']} | {r['issues']} | "
            f"{r['l3']} | {r['found']}/{denom} | {r['deferred']} |"
        )
    print()
    print("verdict counts:", dict(Counter(r["verdict"] for r in rows)))
    if errors:
        print("\nerrors:")
        for e in errors:
            print("-", e)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
