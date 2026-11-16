# Release checklist (v0.1.0-alpha)

> Checklist and evidence template, not a release approval. The version/tag,
> public switch, license/legal conclusion, and any external claim require a
> human sign-off.

## Scope

- Candidate: `doc-harness` v0.1.0-alpha (audit + ledger + diff).
- Goal: a reproducible source/wheel release with honest limits and no private
  material.
- Out of scope: v0.2 rewrite/fix, HTML report, MCP, 30/300-case benchmarks.

## Gates

| # | Gate | Command / evidence | Status |
|---|---|---|---|
| 1 | License/provenance | `LICENSE`, `LICENSE-docs`, `NOTICE`, `docs/process/LICENSE-INVENTORY.md`; `uv run python scripts/check_licenses.py --dist dist --require-deps` | pending release run |
| 2 | Privacy | `uv run python scripts/check_privacy.py` and `--public`; no PII/private paths; public cases carry license + provenance | CI green |
| 3 | CI | `CI gate` on the release commit; Linux 3.11/3.12/3.13 + Windows 3.11/3.13 | pending tag commit |
| 4 | Contract/schema | `uv run python scripts/export_schema.py` no diff; `check_schema_compat.py --base origin/main --require-base`; `schema_version` 2.0.0 | CI green |
| 5 | Tests/coverage | root 27, contracts 10, audit 201; coverage contracts ≥90%, audit ≥85%; ruff/format/mypy/lint-imports | measured 2026-11-06 |
| 6 | Rule registry | `uv run python scripts/check_rules.py` (45 active, unique IDs) | CI green |
| 7 | Benchmark | 6 public pilots (`benchmark/public`), 10 synthetic diff pairs (`benchmark/diff` + `tests/test_diff_pairs.py`); no precision/recall claim | CI green |
| 8 | Changelog/version | `CHANGELOG.md` has the release entry; version consistent across packages/CITATION | human decision |
| 9 | Docs | README (EN/ZH), `docs/reference/cli.md`, quickstart runnable; v0.1 vs v0.2 claims aligned | **stale — see `RELEASE-READINESS.md` Docs blocker (shipped CLI vs docs)** |
| 10 | Security | `SECURITY.md`; no live secrets; gitleaks/full-history scan before public | planned |
| 11 | Build artifacts | `uv build --all-packages`; install wheel in a clean venv; `doc-harness --version` | CI green |
| 12 | Release mechanics | tag, GitHub release notes, wheel + sdist, SHA256SUMS, SBOM | proposed |

## Commands

```bash
uv sync --all-packages --locked
uv run ruff check .
uv run ruff format --check .
uv run mypy -p doc_harness.contracts -p doc_harness.audit
uv run lint-imports
uv run pytest tests -q
uv run pytest packages/doc-harness-contracts/tests -q
uv run pytest packages/doc-harness-audit/tests -q
uv run pytest tests/test_diff_pairs.py -q
uv run python scripts/export_schema.py && git diff --exit-code schema/
uv run python scripts/check_schema_compat.py --base origin/main --require-base
uv run python benchmark/run.py
uv run python scripts/perf_gate.py
uv run python scripts/check_privacy.py
uv run python scripts/check_privacy.py --public
uv run python scripts/check_rules.py
uv build --all-packages
```

## Release steps (after the gates)

1. Decide the version/tag and write the changelog entry.
2. Build from a clean checkout of the signed tag; record the tag SHA.
3. Attach wheel, sdist, SHA256SUMS, and (when available) an SBOM.
4. Publish release notes with compatibility, limits, and upgrade notes.
5. Keep a copy of the CI run URL and the signed checklist.

## Honest limits

- Ledger-lite extracts facts and flags candidates; it does not verify truth.
- No precision/recall, SOTA, or production-grade claim.
- PDF is read-only and not implemented; rewrite/fix are v0.2.
- Public benchmark is synthetic and small; not a quality verdict.

## Rollback

- If a bad artifact is published: remove the release/tag, publish a corrected
  version, and note the incident in the changelog.
- If private material is found: stop the release, remove the artifact, and follow
  the security/privacy process before re-publishing.

## Sign-off

- Release owner: __________
- Version/tag: __________
- Base SHA: __________
- Head SHA (tagged commit): __________
- Decision: [ ] go  [ ] no-go
- Notes:
