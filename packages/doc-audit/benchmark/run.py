#!/usr/bin/env python3
"""Run the v0.1 seed benchmark."""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from doc_audit import audit, validate_report  # noqa: E402
from doc_audit.paths import find_workspace_root  # noqa: E402

WORKSPACE = find_workspace_root()


def main() -> int:
    manifest = json.loads((ROOT / "benchmark" / "manifest.json").read_text(encoding="utf-8"))
    out_dir = ROOT / "benchmark" / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    errors = []
    for case in manifest["cases"]:
        path = WORKSPACE / case["path"]
        if not path.exists():
            errors.append(f"{case['doc_id']}: 文件不存在 {path}")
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
        found = 0
        deferred = 0
        for kf in case.get("known_findings", []):
            if kf.get("requires_llm"):
                deferred += 1
                continue
            for issue in report["issues"]:
                if issue["dimension"] == kf.get("dimension") and issue["severity"] == kf.get("severity"):
                    found += 1
                    break
        rows.append({
            "doc_id": case["doc_id"],
            "genre": report["document"]["genre"],
            "verdict": report["verdict"]["status"],
            "issues": len(report["issues"]),
            "l3": len(report["l3_proposals"]),
            "expected": len(case.get("known_findings", [])),
            "found": found,
            "deferred": deferred,
        })

    print("| doc_id | genre | verdict | issues | L3 | expected/found | deferred (LLM) |")
    print("|---|---|---|---:|---:|---:|---:|")
    for r in rows:
        print(f"| {r['doc_id']} | {r['genre']} | {r['verdict']} | {r['issues']} | {r['l3']} | {r['found']}/{r['expected'] - r['deferred']} | {r['deferred']} |")
    print()
    print("verdict counts:", dict(Counter(r["verdict"] for r in rows)))
    if errors:
        print("\nerrors:")
        for e in errors:
            print("-", e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
