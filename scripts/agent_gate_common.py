"""Shared helpers for the unified review gate and guardian.

This module is imported by scripts that run on trusted base code. It never
imports or executes pull-request code.
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

API = "https://api.github.com"
KILO_APP = "kilo-code-bot"
KILO_LOGIN = "kilo-code-bot[bot]"
KILO_CHECK = "Kilo Code Review"
REVIEW_CHECK = "review-gate"
EVIDENCE_CHECK = "evidence"
CI_GATE = "CI gate"

HARD_PATTERNS = (
    ".github/workflows/**",
    ".github/reviewers.yml",
    ".github/actions/**",
    ".kilo/agent/**",
    ".kilo/command/**",
    ".kilo/skills/**",
    "scripts/**",
    "AGENTS.md",
    "Makefile",
    "pyproject.toml",
    "kilo.json",
    ".mcp.json",
    "**/conftest.py",
    "sitecustomize*.py",
    "usercustomize*.py",
    "GOVERNANCE.md",
    "docs/process/UNIFIED-AGENT-WORKFLOW.md",
    "docs/process/MERGE-GUARDIAN.md",
    "docs/process/REVIEW.md",
    "docs/process/CI.md",
    "docs/process/BRANCH-PROTECTION.md",
    "docs/process/PR-ISSUE-SOP.md",
    "docs/process/WORKING-AGREEMENTS.md",
    "docs/process/WORKING-DISCIPLINE.md",
    "docs/process/AGENT-TEAM.md",
    "docs/PROJECT-PANORAMA.md",
    "docs/PROJECT-MAP.*",
    "packages/doc-harness-contracts/**",
    "schema/**",
)

R2A_PREFIXES = (
    ".github/workflows",
    "scripts",
    "packages/doc-harness-contracts",
    "schema",
)
R2B_PREFIXES = (
    "docs/architecture",
    "docs/adr",
    "docs/rfcs",
    "docs/reference",
    "docs/guides",
    "docs/process",
    "docs/benchmarks",
    "benchmark",
    "packages",
    "deploy",
)
R1_PREFIXES = ("examples", "tests", "src")


DEPENDENCY_FILES = {
    "uv.lock",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "requirements.txt",
    "requirements-dev.txt",
}
DEPENDENCY_TITLE = re.compile(r"from\s+(\d+)\.\S+\s+to\s+(\d+)\.\S+", re.IGNORECASE)


def is_dependency_bot(login: str) -> bool:
    return login in {"dependabot[bot]", "dependabot"} or login.startswith("dependabot[")


def dependency_paths_only(paths: list[str]) -> bool:
    if not paths:
        return False
    return all(path in DEPENDENCY_FILES or path.endswith("/package-lock.json") for path in paths)


def dependency_major_update(title: str) -> bool:
    match = DEPENDENCY_TITLE.search(title)
    return bool(match and match.group(1) != match.group(2))


def now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def api(
    method: str,
    path: str,
    token: str,
    payload: dict[str, Any] | None = None,
    *,
    base: str = API,
) -> Any:
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(
        f"{base}{path}",
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "doc-harness-agent-gate",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read()
            return json.loads(body) if body else None
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"{method} {path}: HTTP {exc.code} {detail}") from exc


def paged(path: str, token: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    page = 1
    while True:
        separator = "&" if "?" in path else "?"
        batch = api("GET", f"{path}{separator}per_page=100&page={page}", token)
        if not batch:
            break
        results.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return results


def repository() -> str:
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not repo:
        raise SystemExit("GITHUB_REPOSITORY is required")
    return repo


def token() -> str:
    value = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not value:
        raise SystemExit("GITHUB_TOKEN is required")
    return value


def event() -> dict[str, Any]:
    path = os.environ.get("GITHUB_EVENT_PATH")
    if not path:
        return {}
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def pr_number(ev: dict[str, Any] | None = None) -> int | None:
    data = ev if ev is not None else event()
    for key in ("pull_request",):
        value = data.get(key)
        if isinstance(value, dict) and value.get("number"):
            return int(value["number"])
    issue = data.get("issue")
    if isinstance(issue, dict) and issue.get("pull_request") and issue.get("number"):
        return int(issue["number"])
    check = data.get("check_run")
    if isinstance(check, dict):
        for pr in check.get("pull_requests") or []:
            if pr.get("number"):
                return int(pr["number"])
    return None


def _under(path: str, prefix: str) -> bool:
    prefix = prefix.rstrip("/")
    return path == prefix or path.startswith(prefix + "/")


def _match(path: str, pattern: str) -> bool:
    if pattern.endswith("/**"):
        return _under(path, pattern[:-3])
    if pattern.startswith("**/"):
        return path == pattern[3:] or path.endswith("/" + pattern[3:])
    return fnmatch.fnmatchcase(path, pattern)


def classify(paths: list[str]) -> dict[str, Any]:
    lowered = []
    for path in paths:
        value = path.replace("\\", "/")
        while value.startswith("./"):
            value = value[2:]
        lowered.append(value)
    hard = any(_match(path, pattern) for path in lowered for pattern in HARD_PATTERNS)
    truth = any(
        path in {"docs/PROJECT-PANORAMA.md", "docs/PROJECT-MAP.html", "docs/PROJECT-MAP.svg"} for path in lowered
    )
    is_test = any(_under(path, "tests") or "/tests/" in path for path in lowered)
    if hard:
        gate_paths = any(
            _under(path, prefix)
            for path in lowered
            for prefix in (".github/workflows", "scripts", "packages/doc-harness-contracts", "schema")
        )
        risk = "R2a" if gate_paths else "R2b"
    elif truth:
        risk = "R2b"
    elif any(_under(path, prefix) for path in lowered for prefix in R2A_PREFIXES):
        risk = "R2a"
    elif any(_under(path, prefix) for path in lowered for prefix in R2B_PREFIXES):
        risk = "R2b"
    elif is_test or any(_under(path, prefix) for path in lowered for prefix in R1_PREFIXES):
        risk = "R1"
    elif any(path.startswith("docs/") or path.lower().endswith((".md", ".txt")) for path in lowered):
        risk = "R0"
    else:
        risk = "R2b"
    return {"risk": risk, "hard": hard, "truth": truth, "paths": lowered}


def parse_kilo(text: str) -> dict[str, Any] | None:
    text = (text or "").strip()
    if not text:
        return None
    try:
        data = json.loads(text)
        if (
            isinstance(data, dict)
            and data.get("schema") == "kilo-verdict-v1"
            and isinstance(data.get("critical"), int)
            and isinstance(data.get("warning"), int)
        ):
            return data
    except ValueError:
        pass
    matches = re.findall(r"kilo-verdict:\s*head=([0-9a-f]{40})\s+critical=(\d+)\s+warning=(\d+)", text)
    if len(matches) != 1:
        return None
    head, critical, warning = matches[0]
    return {"schema": "kilo-verdict-v1", "head_sha": head, "critical": int(critical), "warning": int(warning)}


def parse_kilo_comment(body: str) -> dict[str, Any] | None:
    if "<!-- kilo-review -->" not in body:
        return None
    status = re.search(r"\*\*(?:Status:|状态：)\*\*\s*([^|\n]+)", body)
    if not status:
        return None
    critical = re.search(r"\|\s*\*{0,2}CRITICAL\*{0,2}\s*\|\s*(\d+)\s*\|", body)
    warning = re.search(r"\|\s*\*{0,2}WARNING\*{0,2}\s*\|\s*(\d+)\s*\|", body)
    warning_ids: list[str] = []
    warning_block = body.split("#### WARNING", 1)
    if len(warning_block) == 2:
        section = warning_block[1].split("####", 1)[0]
        warning_ids = [f"{path}:{line}" for path, line in re.findall(r"\|\s*`([^`]+)`\s*\|\s*(\d+)\s*\|", section)]
    status_text = status.group(1).strip()
    critical_count = int(critical.group(1)) if critical else None
    warning_count = int(warning.group(1)) if warning else None
    if "no issues" in status_text.lower():
        critical_count = 0
        warning_count = 0
    invalid = critical_count is None or warning_count is None
    return {
        "status": status_text,
        "critical": critical_count,
        "warning": warning_count,
        "warning_ids": warning_ids,
        "invalid": invalid,
    }


def find_kilo_comment(comments: list[dict[str, Any]], head_date: str = "") -> dict[str, Any] | None:
    candidates = [
        comment
        for comment in comments
        if str((comment.get("user") or {}).get("login")) == KILO_LOGIN
        and "<!-- kilo-review -->" in str(comment.get("body") or "")
    ]
    if not candidates:
        return None
    comment = sorted(candidates, key=lambda item: str(item.get("updated_at") or item.get("created_at") or ""))[-1]
    stamp = str(comment.get("updated_at") or comment.get("created_at") or "")
    if head_date and stamp and stamp < head_date:
        return None
    return comment


def find_check(runs: list[dict[str, Any]], name: str, head: str, *, app: str | None = None) -> dict[str, Any] | None:
    matches = [
        run
        for run in runs
        if str(run.get("name")) == name
        and str(run.get("head_sha")) == head
        and str(run.get("status")) == "completed"
        and (app is None or str((run.get("app") or {}).get("slug")) == app)
    ]
    if not matches:
        return None
    return sorted(matches, key=lambda run: str(run.get("completed_at") or ""))[-1]


def publish_check(
    *,
    repo: str,
    token_value: str,
    head: str,
    conclusion: str,
    summary: str,
    external_id: str,
    title: str = REVIEW_CHECK,
) -> None:
    runs = api(
        "GET",
        f"/repos/{repo}/commits/{head}/check-runs?check_name={urllib.parse.quote(REVIEW_CHECK)}&filter=latest",
        token_value,
    )
    existing = None
    for run in (runs or {}).get("check_runs", []):
        if str(run.get("external_id") or "") == external_id:
            existing = run
            break
    output = {"title": title, "summary": summary[:65000]}
    if existing:
        api(
            "PATCH",
            f"/repos/{repo}/check-runs/{existing['id']}",
            token_value,
            {"status": "completed", "conclusion": conclusion, "completed_at": now(), "output": output},
        )
    else:
        api(
            "POST",
            f"/repos/{repo}/check-runs",
            token_value,
            {
                "name": REVIEW_CHECK,
                "head_sha": head,
                "status": "completed",
                "conclusion": conclusion,
                "completed_at": now(),
                "external_id": external_id,
                "output": output,
            },
        )


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_allowlist(path: str = ".github/reviewers.yml") -> dict[str, list[str]]:
    raw = Path(path).read_text(encoding="utf-8") if Path(path).exists() else ""
    result = {"qa": [], "review": []}
    aliases = {"qa": "qa", "review": "review", "a6": "qa", "a7": "review"}
    section = ""
    for line in raw.splitlines():
        stripped = line.strip()
        key = stripped[:-1] if stripped.endswith(":") else ""
        if key in aliases:
            section = aliases[key]
            continue
        if stripped.startswith("- ") and section:
            result[section].append(stripped[2:].strip())
    return result


def latest_reviews(reviews: list[dict[str, Any]]) -> list[dict[str, Any]]:
    selected: dict[str, dict[str, Any]] = {}
    for review in reviews:
        login = str((review.get("user") or {}).get("login") or "")
        if not login:
            continue
        submitted = str(review.get("submitted_at") or "")
        if login not in selected or submitted >= str(selected[login].get("submitted_at") or ""):
            selected[login] = review
    return list(selected.values())


def approval_for_head(reviews: list[dict[str, Any]], head: str, author: str) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    latest = latest_reviews(reviews)
    approved = [
        review
        for review in latest
        if str(review.get("state")) == "APPROVED"
        and str(review.get("commit_id")) == head
        and str((review.get("user") or {}).get("login")) != author
        and str(review.get("author_association")) in {"OWNER", "MEMBER", "COLLABORATOR"}
    ]
    changes = [
        review
        for review in latest
        if str(review.get("state")) == "CHANGES_REQUESTED"
        and str(review.get("author_association")) in {"OWNER", "MEMBER", "COLLABORATOR"}
    ]
    if changes:
        reasons.append("changes requested on the latest review state")
    if not approved:
        reasons.append("no head-bound human approval")
    return bool(approved) and not changes, reasons


def find_escalation(comments: list[dict[str, Any]], head: str, role: str, allow: list[str], author: str = "") -> bool:
    marker = re.compile(
        r"<!--\s*(?:escalation-v1|review-report-v1)\s+head=([0-9a-f]{40})\s+role=(qa|review|a6|a7)\s+verdict=(PASS|FAIL)\s+report_sha256=([0-9a-f]{64})(?:\s+scope=(normal|owner-self-review))?\s*-->"
    )
    aliases = {"qa": "qa", "a6": "qa", "review": "review", "a7": "review"}
    role = aliases.get(role, role)
    for comment in comments:
        login = str((comment.get("user") or {}).get("login") or "")
        if login not in allow:
            continue
        body = str(comment.get("body") or "")
        match = marker.search(body)
        if not match:
            continue
        if match.group(1) != head:
            continue
        if aliases.get(match.group(2)) != role or match.group(3) != "PASS":
            continue
        if login == author and match.group(5) != "owner-self-review":
            continue
        report = body.replace(match.group(0), "").strip()
        if match.group(4) != sha256(report):
            continue
        return True
    return False


def find_waiver(comments: list[dict[str, Any]], head: str, author: str = "") -> set[str] | None:
    marker = re.compile(
        r"<!--\s*waiver-v1\s+head=([0-9a-f]{40})\s+findings=([^ ]+)\s+expires=([0-9TZ:+-]+)\s+reason=(.+?)\s*-->"
    )
    for comment in comments:
        body = str(comment.get("body") or "")
        match = marker.search(body)
        if not match or match.group(1) != head:
            continue
        association = str(comment.get("author_association") or "")
        login = str((comment.get("user") or {}).get("login") or "")
        if association not in {"OWNER", "MEMBER", "COLLABORATOR"} or (author and login == author):
            continue
        expires = match.group(3)
        try:
            parsed = datetime.fromisoformat(expires.replace("Z", "+00:00"))
        except ValueError:
            continue
        if parsed.tzinfo is None or parsed <= datetime.now(UTC):
            continue
        return {item.strip() for item in match.group(2).split(",") if item.strip()}
    return None


def find_approval_comment(comments: list[dict[str, Any]], head: str, author: str = "") -> str | None:
    marker = re.compile(
        r"<!--\s*approval-v1\s+head=([0-9a-f]{40})\s+verdict=APPROVE\s+scope=(normal|owner-self-review)\s*-->"
    )
    for comment in comments:
        body = str(comment.get("body") or "")
        match = marker.search(body)
        if not match or match.group(1) != head:
            continue
        association = str(comment.get("author_association") or "")
        if association not in {"OWNER", "MEMBER", "COLLABORATOR"}:
            continue
        login = str((comment.get("user") or {}).get("login") or "")
        if login == author and match.group(2) != "owner-self-review":
            continue
        return match.group(2)
    return None


def dispatch_guardian(repo: str, token_value: str, pr: int) -> None:
    api(
        "POST",
        f"/repos/{repo}/actions/workflows/guardian.yml/dispatches",
        token_value,
        {"ref": "main", "inputs": {"pr": str(pr)}},
    )


def main() -> int:
    print("agent_gate_common is a library", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
