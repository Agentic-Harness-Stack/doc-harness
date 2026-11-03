"""Command-line interface for Doc-Harness Audit."""

from __future__ import annotations

import argparse
import contextlib
import sys
from pathlib import Path

from . import __version__
from .api import audit, write_report


def _ensure_utf8_stdio() -> None:
    """Avoid UnicodeEncodeError on Windows consoles with legacy code pages."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            with contextlib.suppress(ValueError, OSError):
                reconfigure(encoding="utf-8", errors="replace")


def _exit_code(report: dict) -> int:
    verdict = report.get("verdict", {})
    status = verdict.get("status")
    if status == "needs_human" or verdict.get("human_signoff_required"):
        return 5
    if status == "fail":
        return 1
    return 0


def _print_summary(report: dict) -> None:
    doc = report["document"]
    verdict = report["verdict"]
    print(f"{verdict['status'].upper()}  {doc['path']}")
    n_issues = len(report["issues"])
    n_l3 = len(report["l3_proposals"])
    print(
        f"{n_issues} issue{'s' if n_issues != 1 else ''} · "
        f"{n_l3} L3 proposal{'s' if n_l3 != 1 else ''} · "
        f"signoff {'required' if verdict.get('human_signoff_required') else 'not required'}"
    )
    grouped: dict[tuple[str, str], int] = {}
    for issue in report["issues"]:
        key = (issue["severity"], issue["title"])
        grouped[key] = grouped.get(key, 0) + 1
    for (severity, title), count in list(grouped.items())[:10]:
        suffix = f" ×{count}" if count > 1 else ""
        print(f"  {severity}  {title}{suffix}")
    if len(grouped) > 10:
        print(f"  … {len(grouped) - 10} more groups (use --json)")


def main(argv: list[str] | None = None) -> int:
    _ensure_utf8_stdio()
    ap = argparse.ArgumentParser(
        prog="doc-harness", description="Audit-first toolchain for Chinese technical documents."
    )
    ap.add_argument("--version", action="version", version=f"doc-harness {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("audit", help="审计一份文档")
    a.add_argument("file", type=Path)
    a.add_argument("--genre", default="auto")
    a.add_argument("--audience", action="append", default=[])
    a.add_argument(
        "--purpose",
        default="unknown",
        choices=["decide", "inform", "comply", "persuade", "record", "expand", "review", "unknown"],
    )
    a.add_argument("--mode", default="standard", choices=["quick", "standard", "deep"])
    a.add_argument("--json", type=Path, default=None, help="写出 JSON 报告")
    a.add_argument("--markdown", type=Path, default=None, help="写出 Markdown 报告")
    a.add_argument("--validate", action="store_true", help="校验报告 schema")
    args = ap.parse_args(argv)

    if args.cmd == "audit":
        if not args.file.exists():
            print(f"error[E_INPUT_NOT_FOUND]: {args.file}", file=sys.stderr)
            return 2
        try:
            report = audit(
                args.file,
                genre=args.genre,
                audience=args.audience,
                purpose=args.purpose,
                mode=args.mode,
            )
        except Exception as exc:
            print(f"error[E_AUDIT_FAILED]: {exc}", file=sys.stderr)
            return 4
        if args.validate:
            from doc_harness.contracts import validate_report

            validate_report(report)
        if args.json:
            write_report(report, out_json=args.json)
        if args.markdown:
            write_report(report, out_md=args.markdown)
        if not args.json and not args.markdown:
            _print_summary(report)
        return _exit_code(report)
    return 2


if __name__ == "__main__":
    sys.exit(main())
