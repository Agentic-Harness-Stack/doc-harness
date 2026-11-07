# License inventory

Status: v1.0, effective 2026-11-03. Scope: code, documentation, vendored code,
runtime dependencies, development tooling, and planned optional integrations.
This inventory supports issue #11 and the public-release gate in
`scripts/check_licenses.py`.

License split for this repository:

- Code, scripts, and the benchmark runner: **Apache-2.0** (`LICENSE`).
- Documentation and synthetic benchmark case text: **CC-BY-4.0** (`LICENSE-docs`).
- Public case text must also carry `license` and `provenance` in
  `benchmark/public/manifest.json`.

"Distributed" means shipped inside the published wheel or sdist. Declared
runtime dependencies are installed separately by the consumer, not bundled.

## 1. First-party material

| Component | Location | License | Distributed | Risk | Notes |
| --- | --- | --- | --- | --- | --- |
| Audit engine, CLI, rules | `packages/doc-harness-audit` | Apache-2.0 | Yes (wheel/sdist) | Low | Includes `_vendor/tech_deai`. |
| Contracts and schemas | `packages/doc-harness-contracts`, `schema/` | Apache-2.0 | Yes (wheel/sdist) | Low | Generated schema is code-adjacent. |
| Benchmark runner and scripts | `benchmark/run.py`, `scripts/` | Apache-2.0 | No (repository only) | Low | Not packaged in the wheel. |
| Documentation, README, design docs | `README*.md`, `docs/` | CC-BY-4.0 | No | Low | Package README is copied into sdist metadata. |
| Public synthetic cases | `benchmark/public/` | CC-BY-4.0 per case | No | Low | Each case records source, author, date, notes. |
| Vendored `tech_deai` prototype | `packages/doc-harness-audit/src/doc_harness/audit/_vendor/tech_deai` | Apache-2.0 | Yes | Low | Relicensed by the project owner, effective 2026-11-03; see `NOTICE`. |

`docx` is the Python import name of **python-docx**, not a separate PyPI
dependency. Do not add the unrelated, unmaintained `docx` package.

## 2. Runtime dependencies (declared, not bundled)

Versions reflect `uv.lock` on 2026-11-03.

| Component | Version | License (SPDX) | Distributed | Risk | Notes |
| --- | --- | --- | --- | --- | --- |
| pydantic | 2.14.2 | MIT | No (declared) | Low | Model validation. |
| pydantic-core | 2.50.2 | MIT | No (transitive) | Low | Compiled core; wheel per platform. |
| annotated-types | locked | MIT | No (transitive) | Low | Pydantic dependency. |
| typing-extensions | locked | PSF-2.0 | No (transitive) | Low | Backports. |
| typing-inspection | locked | MIT | No (transitive) | Low | Pydantic dependency. |
| python-docx | 1.2.0 | MIT | No (declared) | Low | DOCX parsing. |
| docx-revisions | 0.1.5 | MIT | No (declared) | Low | DOCX Track Changes revisions. |
| lxml | 6.1.3 | BSD-3-Clause | No (transitive) | Low | XML parsing for DOCX annotations. |

The runtime closure contains no GPL, AGPL, SSPL, or other strong-copyleft
license marker. `scripts/check_licenses.py --require-deps` re-checks installed
metadata.

## 3. Development tooling (not shipped)

| Component | License (SPDX) | Risk | Notes |
| --- | --- | --- | --- |
| pytest, pytest-cov, pluggy, iniconfig | MIT | Low | Test runner. |
| coverage | Apache-2.0 | Low | Coverage measurement. |
| ruff | MIT | Low | Lint/format. |
| mypy, mypy-extensions, librt, ast-serialize | MIT | Low | Type checking. |
| import-linter, grimp | BSD-2-Clause | Low | Import contracts. |
| click | BSD-3-Clause | Low | CLI dependency of tooling. |
| rich, Pygments, markdown-it-py, mdurl | MIT / BSD-2-Clause | Low | Terminal and Markdown rendering in tooling. |
| pathspec | MPL-2.0 | Low (dev only) | File-level copyleft; not distributed at runtime. |
| packaging | Apache-2.0 OR BSD-2-Clause | Low | Build/runtime tooling. |

## 4. Planned optional integrations (not bundled)

These are referenced in the architecture and roadmap but are **not** current
dependencies and are not in the public wheel or sdist. Re-check the exact version,
transitive dependencies, and model/data terms before adding each one.

| Component | Intended role | License (SPDX) | Risk | Notes |
| --- | --- | --- | --- | --- |
| Docling | High-fidelity parsing | MIT (code) | Medium | Model weights may carry separate terms; verify each artifact before bundling. |
| MarkItDown | Fast Office/HTML parsing | MIT | Low | Verify optional converters. |
| Unstructured | Typed element extraction | Apache-2.0 | Low | Some extras may pull additional terms; audit extras. |
| Vale | Style linting | MIT | Low | External binary; do not redistribute without its license. |
| textlint | Style/rule linting | MIT | Low | Node ecosystem; audit rule packs separately. |
| MiniCheck | Claim-evidence checking | MIT (code) | Medium | Model checkpoints may have separate terms; record before use. |
| FActScore | Factual precision evaluation | MIT | Medium | Verify code and data licenses. |
| RAGAS | Faithfulness metrics | Apache-2.0 | Low | Evaluation only. |
| LangGraph | Agent orchestration | MIT | Low | Optional runtime layer. |
| Pydantic AI | Typed LLM orchestration | MIT | Low | Optional runtime layer. |
| Model Context Protocol SDK | MCP server/client | MIT | Low | Optional runtime layer. |
| LanguageTool | Grammar/style checking | LGPL-2.1 | High | Weak copyleft; do not link into the core without legal review. |
| Marker / PyMuPDF | PDF parsing alternatives | GPL / AGPL family | High | Not allowed in the core; use an optional external process only after review. |

## 5. Rules

1. Add a row here before adding a runtime or vendored dependency.
2. Public artifacts must pass `python3 scripts/check_licenses.py --dist dist
   --require-deps` before release.
3. No GPL, AGPL, SSPL, or other strong-copyleft code in the core or public
   artifacts. Weak-copyleft or model/data licenses need maintainer and legal
   review.
4. Preserve copyright and NOTICE text for any vendored or third-party material.
5. Private-only benchmark data is out of scope for this inventory and must never
   be committed or shipped.
