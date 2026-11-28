"""Deterministic evidence checks for the unified gate.

Runs on trusted base code and reads the PR head with git only. It never imports
or executes pull-request code.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from datetime import date
from pathlib import Path
from typing import Any

BOOTSTRAP_RE = re.compile(r"Bootstrap-Exception:\s*(\d{4}-\d{2}-\d{2})")
SECRET_RE = re.compile(
    r"(?i)(?:sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|BEGIN (?:RSA|OPENSSH|EC) PRIVATE KEY)"
)
CODE_PREFIXES = ("packages/doc-harness-audit", "packages/doc-harness-contracts", "schema", "src", "examples")
TEST_PREFIXES = ("tests", "packages/", "examples/")
SKIP_RE = re.compile(r"(?m)^\+.*(?:pytest\.mark\.(?:skip|xfail)|addopts|--ignore)")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def changed(base: str, head: str) -> list[tuple[str, str]]:
    output = git("diff", "--name-status", f"{base}...{head}")
    rows: list[tuple[str, str]] = []
    for line in output.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2:
            rows.append((parts[0][0], parts[-1]))
    return rows


def additions(base: str, head: str) -> str:
    return git("diff", "--unified=0", f"{base}...{head}")


def _under(path: str, prefix: str) -> bool:
    return path == prefix or path.startswith(prefix.rstrip("/") + "/")


def _is_code(path: str) -> bool:
    return any(_under(path, prefix) for prefix in CODE_PREFIXES) and path.endswith((".py", ".ts", ".js"))


def _is_test(path: str) -> bool:
    return _under(path, "tests") or "/tests/" in path


def _is_doc(path: str) -> bool:
    return path.startswith("docs/") or Path(path).name in {"README.md", "README.zh-CN.md", "CHANGELOG.md"}


def _size(base: str, head: str, rows: list[tuple[str, str]]) -> tuple[int, bool]:
    total = 0
    for _status, path in rows:
        if path.startswith((".kilo/claims/", "schema/", "tests/fixtures/", "benchmark/public/cases/")) or path in {
            "uv.lock",
            "package-lock.json",
            "pnpm-lock.yaml",
            "yarn.lock",
        }:
            continue
        try:
            stat = git("diff", "--numstat", f"{base}...{head}", "--", path).strip()
        except subprocess.CalledProcessError:
            continue
        parts = stat.split("\t")
        if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
            total += int(parts[0]) + int(parts[1])
    return total, len(rows) > 3000


def bootstrap_allowed(labels: set[str], pr_body: str) -> bool:
    if "size:bootstrap" not in labels:
        return False
    match = BOOTSTRAP_RE.search(pr_body)
    if not match:
        return False
    try:
        return date.fromisoformat(match.group(1)) >= date.today()
    except ValueError:
        return False


def evaluate(
    *,
    base: str,
    head: str,
    pr_body: str = "",
    labels: set[str] | None = None,
    dependency_bot: bool = False,
) -> dict[str, Any]:
    labels = labels or set()
    rows = changed(base, head)
    paths = [path for _, path in rows]
    reasons: list[str] = []
    code = [path for path in paths if _is_code(path)]
    tests = [path for path in paths if _is_test(path)]
    docs = [path for path in paths if _is_doc(path)]
    deleted_tests = [path for status, path in rows if status == "D" and _is_test(path)]
    diff = additions(base, head)
    skip_added = bool(SKIP_RE.search(diff))
    modified_tests = [path for status, path in rows if status == "M" and _is_test(path)]
    test_delta = "ok"
    if deleted_tests:
        test_delta = "deleted"
    elif skip_added:
        test_delta = "skipped"
    elif modified_tests:
        test_delta = "modified"

    issue = bool(re.search(r"(?i)\b(?:closes|fixes|resolves|refs)\s+#\d+", pr_body))
    if not issue and not dependency_bot:
        reasons.append("no linked issue (Closes/Fixes/Refs #N)")
    if code and not tests and not dependency_bot:
        reasons.append("code changed without test change")
    if code and not docs and not dependency_bot and not all(_is_test(path) for path in paths):
        reasons.append("code changed without docs/README update")
    if test_delta in {"deleted", "skipped"}:
        reasons.append("tests were deleted or skipped")
    if SECRET_RE.search(diff):
        reasons.append("secret-like string in diff")
    size, too_many = _size(base, head, rows)
    if too_many:
        reasons.append("too many files")
    atomic = "size:atomic" in labels
    if size > 800 and not atomic and "size:bootstrap" not in labels:
        reasons.append("diff exceeds 800 lines without size:atomic")
    elif size > 400 and not atomic and "size:justified" not in labels:
        reasons.append("diff exceeds 400 lines without size:justified")

    signed = True
    try:
        log = git("log", "--format=%B", f"{base}..{head}")
        signed = bool(re.search(r"(?im)^Signed-off-by: .+ <.+>$", log))
    except subprocess.CalledProcessError:
        signed = False
    if not signed:
        reasons.append("missing DCO Signed-off-by")

    verdict = "PASS" if not reasons else "FAIL"
    return {
        "schema": "evidence-v1",
        "base": base,
        "head": head,
        "issue": "ok" if issue else "missing",
        "tests": "ok" if (not code or tests) else "missing",
        "test_delta": test_delta,
        "docs": "ok" if (not code or docs) else "missing",
        "dco": "ok" if signed else "missing",
        "size": size,
        "secret": "found" if SECRET_RE.search(diff) else "ok",
        "files": len(rows),
        "verdict": verdict,
        "reasons": reasons,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--pr-body", default="")
    parser.add_argument("--label", action="append", default=[])
    parser.add_argument("--json-out")
    args = parser.parse_args()
    result = evaluate(base=args.base, head=args.head, pr_body=args.pr_body, labels=set(args.label))
    text = json.dumps(result, indent=2, sort_keys=True)
    if args.json_out:
        Path(args.json_out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
