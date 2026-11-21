#!/usr/bin/env python3
"""Exact-head review gate for the unified agent workflow.

Runs on trusted base code. It reads PR metadata, Kilo's check-run, evidence and
human approvals through the GitHub API; it never checks out or executes PR code.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from agent_gate_common import (
    REVIEW_CHECK,
    api,
    approval_for_head,
    classify,
    dependency_major_update,
    dependency_paths_only,
    dispatch_guardian,
    event,
    find_approval_comment,
    find_check,
    find_escalation,
    find_kilo_comment,
    find_waiver,
    is_dependency_bot,
    paged,
    parse_kilo,
    parse_kilo_comment,
    pr_number,
    publish_check,
    repository,
    token,
)
from evidence_check import evaluate


def dependency_bot(login: str) -> bool:
    return login in {"dependabot[bot]", "dependabot"}


def latest_record(comments: list[dict[str, Any]], trusted: str) -> dict[str, str] | None:
    for comment in reversed(comments):
        if str((comment.get("user") or {}).get("login")) != trusted:
            continue
        body = str(comment.get("body") or "")
        if "review-record: v1" not in [line.strip() for line in body.splitlines()]:
            continue
        fields: dict[str, str] = {}
        for line in body.splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                fields[key.strip()] = value.strip()
        return fields or None
    return None


def _pr(pr: int) -> dict[str, Any]:
    return api("GET", f"/repos/{repository()}/pulls/{pr}", token())


def _files(pr: int) -> list[str]:
    rows = paged(f"/repos/{repository()}/pulls/{pr}/files", token())
    return [str(row.get("filename") or "") for row in rows if row.get("filename")]


def _commit_date(head: str) -> str:
    try:
        data = api("GET", f"/repos/{repository()}/commits/{head}", token())
    except RuntimeError:
        return ""
    return str((((data or {}).get("commit") or {}).get("committer") or {}).get("date") or "")


def _runs(head: str) -> list[dict[str, Any]]:
    data = api("GET", f"/repos/{repository()}/commits/{head}/check-runs?per_page=100&filter=latest", token())
    return list((data or {}).get("check_runs", []))


def _ensure_refs(pr: int, base: str, head: str) -> None:
    for ref in (f"pull/{pr}/head", base):
        try:
            subprocess.run(
                ["git", "fetch", "--no-tags", "origin", ref],
                capture_output=True,
                text=True,
                check=True,
            )
        except (OSError, subprocess.CalledProcessError):
            continue


def evaluate_pr(pr_number_value: int) -> tuple[bool, str, dict[str, Any]]:
    pr = _pr(pr_number_value)
    head = str(pr["head"]["sha"])
    base = str(pr["base"]["sha"])
    head_date = _commit_date(head)
    _ensure_refs(pr_number_value, base, head)
    author = str((pr.get("user") or {}).get("login") or "")
    title = str(pr.get("title") or "")
    labels = {str(item.get("name")) for item in pr.get("labels") or []}
    body = str(pr.get("body") or "")
    paths = _files(pr_number_value)
    risk = classify(paths)
    dependency_bot = is_dependency_bot(author) and dependency_paths_only(paths)
    if dependency_bot and not dependency_major_update(title):
        risk = {"risk": "R1", "hard": False, "truth": False, "paths": paths}
    if labels & {"security-incident", "risk:security", "r3"}:
        risk["risk"] = "R3"
        risk["hard"] = True
    if risk["truth"] and risk["risk"] != "R3":
        risk["risk"] = "R2a"
    comments = paged(f"/repos/{repository()}/issues/{pr_number_value}/comments", token())
    reviews = paged(f"/repos/{repository()}/pulls/{pr_number_value}/reviews", token())
    runs = _runs(head)

    kilo = find_check(runs, "Kilo Code Review", head, app="kilo-code-bot")
    kilo_comment = find_kilo_comment(comments, head_date)
    kilo_verdict = parse_kilo(str((kilo or {}).get("output", {}).get("text") or ""))
    if kilo_comment is not None:
        kilo_verdict = parse_kilo_comment(str(kilo_comment.get("body") or "")) or kilo_verdict
    waiver = find_waiver(comments, head, author)

    try:
        evidence = evaluate(
            base=base,
            head=head,
            pr_body=body,
            labels=labels,
            dependency_bot=dependency_bot,
        )
    except Exception as exc:
        evidence = {"verdict": "FAIL", "reasons": [f"evidence error: {type(exc).__name__}"]}
    size_atomic = int(evidence.get("size") or 0) > 800 and "size:atomic" in labels
    if size_atomic and str(risk["risk"]) not in {"R2a", "R3"}:
        risk["risk"] = "R2a"
    approval, approval_reasons = approval_for_head(reviews, head, author)
    approval_scope = find_approval_comment(comments, head, author)
    if approval_scope:
        approval = True
    allow = {"qa": [], "review": []}
    try:
        from agent_gate_common import read_allowlist

        allow = read_allowlist()
    except OSError:
        pass
    adversarial_review = find_escalation(comments, head, "review", allow.get("review", []), author)

    reasons: list[str] = []
    needs_human = bool(risk["truth"])
    if str(risk["risk"]) == "R3":
        reasons.append("R3/security changes require human handling")
    if dependency_bot and not dependency_major_update(title):
        pass
    elif kilo is None or kilo_comment is None:
        reasons.append(f"waiting for Kilo Code Review on {head}")
    elif kilo_verdict is None:
        reasons.append("Kilo output is not a parseable kilo-verdict")
    else:
        verdict_head = str(kilo_verdict.get("head_sha") or head)
        if verdict_head != head:
            reasons.append("Kilo verdict is not bound to the PR head")
        critical = kilo_verdict.get("critical")
        warning = kilo_verdict.get("warning")
        status_text = str(kilo_verdict.get("status") or "").lower()
        warning_ids = set(kilo_verdict.get("warning_ids") or [])
        if "no issues" in status_text:
            pass
        elif critical is None or warning is None:
            reasons.append("Kilo verdict is missing CRITICAL/WARNING counts")
        elif int(critical) > 0:
            reasons.append("Kilo CRITICAL findings")
        elif int(warning) > 0:
            if not waiver:
                reasons.append("Kilo WARNING findings without a head-bound waiver")
            elif warning_ids and not warning_ids <= set(waiver):
                reasons.append("waiver does not cover every Kilo WARNING finding")
    if str(risk["risk"]) == "R0":
        if evidence.get("dco") != "ok":
            reasons.append("R0 requires DCO")
        if evidence.get("secret") != "ok":
            reasons.append("R0 secret scan failed")
        if evidence.get("size") and int(evidence["size"]) > 800 and "size:bootstrap" not in labels:
            reasons.append("R0 exceeds the size limit")
    if str(risk["risk"]) == "R0":
        if evidence.get("dco") != "ok":
            reasons.append("R0 requires DCO")
        if evidence.get("secret") != "ok":
            reasons.append("R0 secret scan failed")
        if evidence.get("size") and int(evidence["size"]) > 800 and "size:bootstrap" not in labels:
            reasons.append("R0 exceeds the size limit")
    if str(risk["risk"]) in {"R1", "R2a", "R2b"} and evidence.get("verdict") != "PASS":
        reasons.extend(evidence.get("reasons") or ["evidence check failed"])
    if str(risk["risk"]) in {"R2a", "R2b"} and not approval:
        reasons.extend(approval_reasons or ["R2 requires a head-bound human approval"])
    if str(risk["risk"]) == "R2a" and not adversarial_review:
        reasons.append("R2a requires an independent adversarial review report on the head")

    conclusion = "success" if not reasons else "failure"
    summary = {
        "schema": "review-gate-v1",
        "head_sha": head,
        "risk": risk["risk"],
        "dependency_bot": dependency_bot,
        "hard": risk["hard"],
        "size_atomic": size_atomic,
        "truth": risk["truth"],
        "needs_human": needs_human,
        "kilo": {
            "present": kilo is not None,
            "comment": kilo_comment is not None,
            "source": "comment" if kilo_comment is not None else "check_run",
            "critical": int((kilo_verdict or {}).get("critical") or 0),
            "warning": int((kilo_verdict or {}).get("warning") or 0),
            "waived": waiver,
        },
        "evidence": evidence,
        "approval": approval,
        "approval_source": approval_scope or ("github_review" if approval else None),
        "adversarial_review": adversarial_review,
        "reasons": reasons,
    }
    return conclusion == "success", conclusion, summary


def _resolve_pr() -> int | None:
    number = pr_number()
    if number:
        return number
    data = event()
    check = data.get("check_run") or {}
    sha = str(check.get("head_sha") or (check.get("check_suite") or {}).get("head_sha") or "")
    if not sha:
        return None
    prs = api("GET", f"/repos/{repository()}/commits/{sha}/pulls", token())
    if isinstance(prs, list) and len(prs) == 1 and prs[0].get("number"):
        return int(prs[0]["number"])
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--pr", type=int)
    parser.add_argument("--json-out")
    parser.add_argument("--dispatch", action="store_true")
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()
    if args.all:
        numbers = [int(item["number"]) for item in paged(f"/repos/{repository()}/pulls?state=open", token())]
        ok = True
        for number in numbers:
            passed, conclusion, summary = evaluate_pr(number)
            text = json.dumps(summary, indent=2, sort_keys=True)
            print(text)
            if args.apply:
                publish_check(
                    repo=repository(),
                    token_value=token(),
                    head=str(summary["head_sha"]),
                    conclusion=conclusion,
                    summary=text,
                    external_id=f"{REVIEW_CHECK}:{summary['head_sha']}",
                )
            ok = ok and passed
        return 0 if ok else 1
    number = args.pr or _resolve_pr()
    if not number:
        print("cannot determine PR number", file=sys.stderr)
        return 2
    pr_state = _pr(number)
    if str(pr_state.get("state")) != "open" or pr_state.get("merged_at"):
        print("PR is closed or merged; skipping")
        return 0
    ok, conclusion, summary = evaluate_pr(number)
    text = json.dumps(summary, indent=2, sort_keys=True)
    if args.json_out:
        Path(args.json_out).write_text(text + "\n", encoding="utf-8")
    print(text)
    if args.apply:
        publish_check(
            repo=repository(),
            token_value=token(),
            head=str(summary["head_sha"]),
            conclusion=conclusion,
            summary=text,
            external_id=f"{REVIEW_CHECK}:{summary['head_sha']}",
        )
        if ok and args.dispatch and not summary.get("needs_human"):
            try:
                dispatch_guardian(repository(), token(), number)
            except RuntimeError as exc:
                print(f"guardian dispatch failed: {exc}", file=sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
