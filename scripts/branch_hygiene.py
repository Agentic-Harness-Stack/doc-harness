#!/usr/bin/env python3
"""Reclaim remote branches whose content is already in main.

Dry-run by default. --apply deletes only provably merged or tree-equivalent
branches, skips branches with open PRs, and never touches main or dependabot.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

PROTECTED_NAMES = {"main", "HEAD", "gh-pages"}
PROTECTED_PREFIXES = ("dependabot/", "release/")


def git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=False)


def git_ok(*args: str) -> str:
    result = git(*args)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip())
    return result.stdout


def api(method: str, path: str, token: str) -> object:
    request = urllib.request.Request(
        "https://api.github.com" + path,
        method=method,
        data=b"" if method == "DELETE" else None,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "doc-harness-branch-hygiene",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = response.read()
        return json.loads(body) if body else None


def open_prs(repo: str, token: str) -> set[str]:
    result: set[str] = set()
    page = 1
    while True:
        batch = api("GET", f"/repos/{repo}/pulls?state=open&per_page=100&page={page}", token)
        if not isinstance(batch, list) or not batch:
            return result
        result.update(str(item["head"]["ref"]) for item in batch)
        if len(batch) < 100:
            return result
        page += 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--repo")
    args = parser.parse_args()
    token = os.environ.get("GITHUB_TOKEN", "")
    if not args.repo or not token:
        print("branch hygiene requires --repo and GITHUB_TOKEN to check open PRs")
        return 2
    git_ok("fetch", "origin", "--prune")
    branches = []
    for line in git_ok("for-each-ref", "--format=%(refname:short)", "refs/remotes/origin").splitlines():
        branch = line.removeprefix("origin/")
        if branch in PROTECTED_NAMES or branch.startswith(PROTECTED_PREFIXES):
            continue
        branches.append(branch)
    active = open_prs(args.repo, token) if args.repo and token else set()
    deleted = 0
    for branch in sorted(branches):
        if branch in active:
            print(f"keep open-pr {branch}")
            continue
        ancestor = git("merge-base", "--is-ancestor", f"origin/{branch}", "origin/main").returncode == 0
        equal_tree = git("diff", "--quiet", "origin/main..origin/branch").returncode == 0
        if not (ancestor or equal_tree):
            print(f"keep unique {branch}")
            continue
        if not args.apply:
            print(f"would delete {branch}")
            continue
        try:
            ref = api("GET", f"/repos/{args.repo}/git/refs/heads/{urllib.parse.quote(branch, safe='')}", token)
            if (
                not isinstance(ref, dict)
                or ref.get("object", {}).get("sha") != git_ok("rev-parse", f"origin/{branch}").strip()
            ):
                print(f"keep moved {branch}")
                continue
            api("DELETE", f"/repos/{args.repo}/git/refs/heads/{urllib.parse.quote(branch, safe='')}", token)
        except urllib.error.HTTPError as exc:
            print(f"keep delete-failed {branch}: HTTP {exc.code}")
            continue
        deleted += 1
        print(f"deleted {branch}")
    print(f"summary: candidates={len(branches)} deleted={deleted} apply={args.apply}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
