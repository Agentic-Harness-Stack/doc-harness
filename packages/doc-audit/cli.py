#!/usr/bin/env python3
"""CLI for Document Audit Engine v0.1."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from doc_audit import audit, validate_report, write_report  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Document Audit Engine v0.1")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("audit", help="审计一份文档")
    a.add_argument("file", type=Path)
    a.add_argument("--genre", default="auto")
    a.add_argument("--audience", action="append", default=[])
    a.add_argument("--purpose", default="unknown", choices=["decide", "inform", "comply", "persuade", "record", "expand", "review", "unknown"])
    a.add_argument("--mode", default="standard", choices=["quick", "standard", "deep"])
    a.add_argument("--json", type=Path, default=None, help="写出 JSON 报告")
    a.add_argument("--markdown", type=Path, default=None, help="写出 Markdown 报告")
    a.add_argument("--validate", action="store_true", help="校验报告 schema")
    args = ap.parse_args()

    if args.cmd == "audit":
        if not args.file.exists():
            print(f"文件不存在：{args.file}", file=sys.stderr)
            return 1
        report = audit(args.file, genre=args.genre, audience=args.audience, purpose=args.purpose, mode=args.mode)
        if args.validate:
            validate_report(report)
        if args.json:
            write_report(report, out_json=args.json)
        if args.markdown:
            write_report(report, out_md=args.markdown)
        if not args.json and not args.markdown:
            print(json.dumps({
                "report_id": report["report_id"],
                "document": report["document"]["path"],
                "verdict": report["verdict"],
                "issues": len(report["issues"]),
                "l3_proposals": len(report["l3_proposals"]),
                "needs_human": len(report["needs_human"]),
            }, ensure_ascii=False, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
