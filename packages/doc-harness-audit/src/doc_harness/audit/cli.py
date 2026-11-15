"""Command-line interface for Doc-Harness Audit."""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import sys
from pathlib import Path

from . import __version__
from .api import (
    audit,
    build_claim_graph,
    build_fact_graph,
    build_lead_packet,
    build_ledger,
    build_truth_report,
    diff_documents,
    render_rewrite_markdown,
    render_truth_markdown,
    rewrite_document,
    write_diff,
    write_lead_packet,
    write_ledger,
    write_report,
    write_truth,
)
from .apply import ApplyError, apply_rewrite, atomic_write, sign_signoff
from .diff import DiffReport, render_diff_markdown
from .ingest import extract
from .ingest.formats import FormatError, ensure_supported
from .ledger import render_ledger_markdown


def _same_file(left: Path, right: Path) -> bool:
    try:
        return os.path.samefile(left, right)
    except OSError:
        return left.resolve() == right.resolve()


def _print_format_error(exc: FormatError) -> int:
    print(f"error[{exc.code}]: {exc.message}", file=sys.stderr)
    return 2


def _check_format(path: Path) -> int | None:
    try:
        ensure_supported(path)
    except FormatError as exc:
        return _print_format_error(exc)
    return None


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
    a.add_argument("--ledger", action="store_true", help="运行 ledger-lite 并将事实保真标为 partial")

    ledger_parser = sub.add_parser("ledger", help="抽取事实账本（ledger-lite）")
    ledger_parser.add_argument("file", type=Path)
    ledger_parser.add_argument("--json", type=Path, default=None, help="写出 JSON 账本")
    ledger_parser.add_argument("--markdown", type=Path, default=None, help="写出 Markdown 账本")
    ledger_parser.add_argument("--format", choices=["json", "markdown"], default="json", help="stdout 格式")

    diff_parser = sub.add_parser("diff", help="对比原文与改写稿的受保护事实漂移")
    diff_parser.add_argument("source", type=Path, help="原文")
    diff_parser.add_argument("rewrite", type=Path, help="改写稿")
    diff_parser.add_argument("--json", type=Path, default=None, help="写出 JSON 漂移报告")
    diff_parser.add_argument("--markdown", type=Path, default=None, help="写出 Markdown 漂移报告")
    diff_parser.add_argument("--format", choices=["json", "markdown"], default="markdown", help="stdout 格式")

    facts_parser = sub.add_parser("facts", help="抽取 slot-complete 受保护事实（只读）")
    facts_parser.add_argument("file", type=Path)
    facts_parser.add_argument("--json", type=Path, default=None, help="写出 JSON fact graph")

    claims_parser = sub.add_parser("claims", help="抽取 claim/evidence 图（只读）")
    claims_parser.add_argument("file", type=Path)
    claims_parser.add_argument("--json", type=Path, default=None, help="写出 JSON claim graph")

    review_parser = sub.add_parser("review", help="只读 review：audit + facts + claims")
    review_parser.add_argument("file", type=Path)
    review_parser.add_argument("--json", type=Path, default=None, help="写出 JSON review")
    review_parser.add_argument("--truth", action="store_true", help="附加只读 truth/grounding 报告")
    review_parser.add_argument("--lead-packet", type=Path, default=None, help="写出只读 LeadPacket Markdown")

    truth_parser = sub.add_parser("truth", help="只读真伪/一致性检查（grounding，不是外部事实核验）")
    truth_parser.add_argument("file", type=Path)
    truth_parser.add_argument("--candidate", type=Path, default=None, help="外部候选改写；检查事实/claim 漂移")
    truth_parser.add_argument("--json", type=Path, default=None, help="写出 JSON truth 报告")
    truth_parser.add_argument("--markdown", type=Path, default=None, help="写出 Markdown truth 报告")
    truth_parser.add_argument("--format", choices=["json", "markdown"], default="json", help="stdout 格式")
    truth_parser.add_argument(
        "--fail-on",
        action="append",
        choices=["P0", "P1", "P2"],
        default=[],
        help="命中指定 severity 时退出 1；默认只读、退出 0",
    )
    truth_parser.add_argument("--as-of", default="", help="评估基准日期（仅记录，不参与当前检查）")

    rewrite_parser = sub.add_parser("rewrite", help="验证候选改写：plan + in-memory draft + fact/claim verification")
    rewrite_parser.add_argument("source", type=Path)
    rewrite_parser.add_argument("--candidate", type=Path, required=True, help="外部改写稿")
    rewrite_parser.add_argument("--json", type=Path, default=None, help="写出 JSON result")
    rewrite_parser.add_argument("--markdown", type=Path, default=None, help="写出 Markdown result")

    apply_parser = sub.add_parser("apply", help="签核后应用已验证草案：默认写副本，原地写入需显式 --in-place")
    apply_parser.add_argument("source", type=Path)
    apply_parser.add_argument("--candidate", type=Path, required=True, help="外部改写稿")
    apply_parser.add_argument("--signoff", type=Path, required=True, help="SignoffRecord JSON")
    apply_parser.add_argument("--output", type=Path, default=None, help="输出副本路径")
    apply_parser.add_argument("--in-place", action="store_true", help="显式原地写入（会先备份）")
    apply_parser.add_argument("--json", type=Path, default=None, help="写出 ApplyResult JSON")

    signoff_parser = sub.add_parser("signoff", help="用预共享密钥签署草案哈希（HMAC-SHA256）")
    signoff_parser.add_argument("--draft-sha256", required=True)
    signoff_parser.add_argument("--source-sha256", required=True)
    signoff_parser.add_argument("--verification-sha256", required=True)
    signoff_parser.add_argument("--candidate-sha256", required=True)
    signoff_parser.add_argument("--principal", required=True)
    signoff_parser.add_argument("--decision", choices=["approved", "rejected"], default="approved")
    signoff_parser.add_argument("--scope", action="append", default=[])
    signoff_parser.add_argument("--expires-at", required=True, help="RFC 3339，必须带时区")
    signoff_parser.add_argument("--rationale", default="")
    signoff_parser.add_argument("--key-id", default="default")
    signoff_parser.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)

    if args.cmd == "audit":
        if not args.file.exists():
            print(f"error[E_INPUT_NOT_FOUND]: {args.file}", file=sys.stderr)
            return 2
        format_code = _check_format(args.file)
        if format_code is not None:
            return format_code
        try:
            report = audit(
                args.file,
                genre=args.genre,
                audience=args.audience,
                purpose=args.purpose,
                mode=args.mode,
                ledger=args.ledger,
            )
        except FormatError as exc:
            return _print_format_error(exc)
        except Exception as exc:
            print(f"error[E_AUDIT_FAILED]: {exc}", file=sys.stderr)
            return 4
        if args.json:
            write_report(report, out_json=args.json)
        if args.markdown:
            write_report(report, out_md=args.markdown)
        if not args.json and not args.markdown:
            _print_summary(report)
        return _exit_code(report)
    if args.cmd == "ledger":
        if not args.file.exists():
            print(f"error[E_INPUT_NOT_FOUND]: {args.file}", file=sys.stderr)
            return 2
        format_code = _check_format(args.file)
        if format_code is not None:
            return format_code
        try:
            ledger = build_ledger(args.file)
        except FormatError as exc:
            return _print_format_error(exc)
        except Exception as exc:
            print(f"error[E_LEDGER_FAILED]: {exc}", file=sys.stderr)
            return 4
        if args.json:
            write_ledger(ledger, out_json=args.json)
        if args.markdown:
            write_ledger(ledger, out_md=args.markdown)
        if args.json or args.markdown:
            return 0

        if args.format == "markdown":
            print(render_ledger_markdown(ledger), end="")
        else:
            print(json.dumps(ledger.to_dict(), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "diff":
        inputs = (args.source, args.rewrite)
        for path in inputs:
            if not path.exists():
                print(f"error[E_INPUT_NOT_FOUND]: {path}", file=sys.stderr)
                return 2
            format_code = _check_format(path)
            if format_code is not None:
                return format_code
        try:
            diff_report: DiffReport = diff_documents(args.source, args.rewrite)
        except FormatError as exc:
            return _print_format_error(exc)
        except Exception as exc:
            print(f"error[E_DIFF_FAILED]: {exc}", file=sys.stderr)
            return 4
        if args.json:
            write_diff(diff_report, out_json=args.json)
        if args.markdown:
            write_diff(diff_report, out_md=args.markdown)
        if not args.json and not args.markdown:
            if args.format == "json":
                print(json.dumps(diff_report.to_dict(), ensure_ascii=False, indent=2))
            else:
                print(render_diff_markdown(diff_report), end="")
        return 1 if diff_report.has_hard_drift else 0
    if args.cmd == "facts":
        if not args.file.exists():
            print(f"error[E_INPUT_NOT_FOUND]: {args.file}", file=sys.stderr)
            return 2
        format_code = _check_format(args.file)
        if format_code is not None:
            return format_code
        try:
            graph = build_fact_graph(args.file)
        except FormatError as exc:
            return _print_format_error(exc)
        except Exception as exc:
            print(f"error[E_FACTS_FAILED]: {exc}", file=sys.stderr)
            return 4
        payload = json.dumps(graph.to_dict(), ensure_ascii=False, indent=2)
        if args.json:
            args.json.parent.mkdir(parents=True, exist_ok=True)
            with args.json.open("w", encoding="utf-8", newline="\n") as fh:
                fh.write(payload + "\n")
        else:
            print(payload)
        return 0
    if args.cmd == "claims":
        if not args.file.exists():
            print(f"error[E_INPUT_NOT_FOUND]: {args.file}", file=sys.stderr)
            return 2
        format_code = _check_format(args.file)
        if format_code is not None:
            return format_code
        try:
            claim_graph = build_claim_graph(args.file)
        except FormatError as exc:
            return _print_format_error(exc)
        except Exception as exc:
            print(f"error[E_CLAIMS_FAILED]: {exc}", file=sys.stderr)
            return 4
        payload = json.dumps(claim_graph.to_dict(), ensure_ascii=False, indent=2)
        if args.json:
            args.json.parent.mkdir(parents=True, exist_ok=True)
            with args.json.open("w", encoding="utf-8", newline="\n") as fh:
                fh.write(payload + "\n")
        else:
            print(payload)
        return 0
    if args.cmd == "truth":
        if args.json and args.markdown and _same_file(args.json, args.markdown):
            print("error[E_OUTPUT_CONFLICT]: --json and --markdown must not alias", file=sys.stderr)
            return 2
        if args.json and _same_file(args.json, args.file):
            print("error[E_OUTPUT_IS_SOURCE]: --json must not overwrite the source", file=sys.stderr)
            return 2
        if args.markdown and _same_file(args.markdown, args.file):
            print("error[E_OUTPUT_IS_SOURCE]: --markdown must not overwrite the source", file=sys.stderr)
            return 2
        if not args.file.exists():
            print(f"error[E_INPUT_NOT_FOUND]: {args.file}", file=sys.stderr)
            return 2
        format_code = _check_format(args.file)
        if format_code is not None:
            return format_code
        if args.candidate is not None:
            if not args.candidate.exists():
                print(f"error[E_INPUT_NOT_FOUND]: {args.candidate}", file=sys.stderr)
                return 2
            format_code = _check_format(args.candidate)
            if format_code is not None:
                return format_code
            if args.json and _same_file(args.json, args.candidate):
                print("error[E_OUTPUT_CONFLICT]: --json must not overwrite the candidate", file=sys.stderr)
                return 2
            if args.markdown and _same_file(args.markdown, args.candidate):
                print("error[E_OUTPUT_CONFLICT]: --markdown must not overwrite the candidate", file=sys.stderr)
                return 2
        try:
            from doc_harness.contracts import TruthPolicy

            policy = TruthPolicy(fail_on=args.fail_on, as_of=args.as_of)
            truth_report = build_truth_report(args.file, candidate=args.candidate, policy=policy)
        except FormatError as exc:
            return _print_format_error(exc)
        except Exception as exc:
            print(f"error[E_TRUTH_FAILED]: {exc}", file=sys.stderr)
            return 4
        payload = json.dumps(truth_report.to_dict(), ensure_ascii=False, indent=2)
        try:
            if args.json:
                write_truth(truth_report, out_json=args.json)
            if args.markdown:
                write_truth(truth_report, out_md=args.markdown)
        except Exception as exc:
            print(f"error[E_TRUTH_FAILED]: {exc}", file=sys.stderr)
            return 4
        if not args.json and not args.markdown:
            if args.format == "markdown":
                print(render_truth_markdown(truth_report), end="")
            else:
                print(payload)
        if args.fail_on and any(finding.severity in args.fail_on for finding in truth_report.findings):
            return 1
        return 0
    if args.cmd == "review":
        if args.json and _same_file(args.json, args.file):
            print("error[E_OUTPUT_IS_SOURCE]: --json must not overwrite the source", file=sys.stderr)
            return 2
        if args.lead_packet and _same_file(args.lead_packet, args.file):
            print("error[E_OUTPUT_IS_SOURCE]: --lead-packet must not overwrite the source", file=sys.stderr)
            return 2
        if not args.file.exists():
            print(f"error[E_INPUT_NOT_FOUND]: {args.file}", file=sys.stderr)
            return 2
        format_code = _check_format(args.file)
        if format_code is not None:
            return format_code
        try:
            report = audit(args.file)
            source_text, source_blocks = extract(args.file)
            facts = build_fact_graph(args.file, text=source_text, blocks=source_blocks)
            claims = build_claim_graph(args.file, text=source_text, blocks=source_blocks, fact_graph=facts)
            truth_payload: dict | None = None
            truth_report_obj = None
            if args.truth:
                from doc_harness.contracts import TruthPolicy

                truth_report_obj = build_truth_report(
                    args.file,
                    policy=TruthPolicy(),
                    fact_graph=facts,
                    claim_graph=claims,
                    text=source_text,
                    blocks=source_blocks,
                )
                truth_payload = truth_report_obj.to_dict()
        except FormatError as exc:
            return _print_format_error(exc)
        except Exception as exc:
            print(f"error[E_REVIEW_FAILED]: {exc}", file=sys.stderr)
            return 4
        payload_obj: dict = {"audit": report, "facts": facts.to_dict(), "claims": claims.to_dict()}
        if truth_payload is not None:
            payload_obj["truth"] = truth_payload
        payload = json.dumps(payload_obj, ensure_ascii=False, indent=2)
        if args.lead_packet:
            from doc_harness.contracts import AuditReport

            try:
                packet = build_lead_packet(
                    args.file,
                    audit_report=AuditReport.from_dict(report),
                    truth_report=truth_report_obj,
                )
                write_lead_packet(packet, out_md=args.lead_packet)
            except Exception as exc:
                print(f"error[E_REVIEW_FAILED]: {exc}", file=sys.stderr)
                return 4
        if args.json:
            args.json.parent.mkdir(parents=True, exist_ok=True)
            with args.json.open("w", encoding="utf-8", newline="\n") as fh:
                fh.write(payload + "\n")
        else:
            print(payload)
        return 0
    if args.cmd == "rewrite":
        for path in (args.source, args.candidate):
            if not path.exists():
                print(f"error[E_INPUT_NOT_FOUND]: {path}", file=sys.stderr)
                return 2
        for path in (args.source, args.candidate):
            format_code = _check_format(path)
            if format_code is not None:
                return format_code
        if args.json and _same_file(args.json, args.source):
            print("error[E_OUTPUT_IS_SOURCE]: --json must not overwrite the source", file=sys.stderr)
            return 2
        if args.markdown and _same_file(args.markdown, args.source):
            print("error[E_OUTPUT_IS_SOURCE]: --markdown must not overwrite the source", file=sys.stderr)
            return 2
        try:
            result = rewrite_document(args.source, args.candidate)
        except FormatError as exc:
            return _print_format_error(exc)
        except Exception as exc:
            print(f"error[E_REWRITE_FAILED]: {exc}", file=sys.stderr)
            return 4
        payload = json.dumps(result.to_dict(), ensure_ascii=False, indent=2)
        markdown = render_rewrite_markdown(result)
        if args.json:
            args.json.parent.mkdir(parents=True, exist_ok=True)
            with args.json.open("w", encoding="utf-8", newline="\n") as fh:
                fh.write(payload + "\n")
        if args.markdown:
            args.markdown.parent.mkdir(parents=True, exist_ok=True)
            with args.markdown.open("w", encoding="utf-8", newline="\n") as fh:
                fh.write(markdown)
        if not args.json and not args.markdown:
            print(markdown, end="")
        return 1 if result.verification.blocked else 0
    if args.cmd == "signoff":
        try:
            record = sign_signoff(
                draft_sha256=args.draft_sha256,
                source_sha256=args.source_sha256,
                verification_sha256=args.verification_sha256,
                candidate_sha256=args.candidate_sha256,
                principal=args.principal,
                decision=args.decision,
                scope=args.scope,
                expires_at=args.expires_at,
                rationale=args.rationale,
                key_id=args.key_id,
            )
        except ApplyError as exc:
            print(f"error[{exc.code}]: {exc.message}", file=sys.stderr)
            return 2
        if args.out.exists():
            print(f"error[E_OUTPUT_EXISTS]: {args.out}", file=sys.stderr)
            return 2
        args.out.parent.mkdir(parents=True, exist_ok=True)
        atomic_write(args.out, (record.model_dump_json(indent=2) + "\n").encode("utf-8"))
        print(record.signoff_id)
        return 0
    if args.cmd == "apply":
        for path in (args.source, args.candidate, args.signoff):
            if not path.exists():
                print(f"error[E_INPUT_NOT_FOUND]: {path}", file=sys.stderr)
                return 2
        default_output = args.source.with_name(f"{args.source.stem}.fixed{args.source.suffix}")
        protected = [args.source, args.candidate, args.signoff, args.output, default_output]
        if args.json and any(path is not None and _same_file(args.json, path) for path in protected):
            print("error[E_OUTPUT_CONFLICT]: --json must not overwrite an input or the output", file=sys.stderr)
            return 2
        format_code = _check_format(args.source)
        if format_code is not None:
            return format_code
        format_code = _check_format(args.candidate)
        if format_code is not None:
            return format_code
        try:
            from doc_harness.contracts import SignoffRecord

            signoff = SignoffRecord.model_validate_json(args.signoff.read_text(encoding="utf-8-sig"))
            result = rewrite_document(args.source, args.candidate)
            applied = apply_rewrite(
                args.source,
                result,
                signoff,
                output=args.output,
                in_place=args.in_place,
            )
        except ApplyError as exc:
            print(f"error[{exc.code}]: {exc.message}", file=sys.stderr)
            return 1
        except FormatError as exc:
            return _print_format_error(exc)
        except Exception as exc:
            print(f"error[E_APPLY_FAILED]: {exc}", file=sys.stderr)
            return 4
        payload = json.dumps(applied.to_dict(), ensure_ascii=False, indent=2)
        if args.json:
            args.json.parent.mkdir(parents=True, exist_ok=True)
            with args.json.open("w", encoding="utf-8", newline="\n") as fh:
                fh.write(payload + "\n")
        else:
            print(payload)
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
