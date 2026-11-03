# Data policy

Status: v1.0, effective 2026-11-03. Scope: repository, issues, pull requests,
CI, local runs, reports, logs, benchmark data, and release artifacts. This policy
also serves the privacy and licensing tasks in issue #11.

Related: [benchmark case design](../benchmarks/case-design.md) ·
[benchmark methodology](../benchmarks/methodology.md) ·
[license inventory](LICENSE-INVENTORY.md) · [review checklist](REVIEW.md) ·
[working agreements](WORKING-AGREEMENTS.md).

## 1. Data classes

| Class | Examples | Allowed locations | CI / logs | Sharing |
| --- | --- | --- | --- | --- |
| **Public synthetic** | Synthetic benchmark cases, docs examples, fixtures written for this repo | Repository, public benchmark, public docs | Allowed | Public under the stated license; provenance required. |
| **Internal** | Real but non-public drafts, internal metrics, customer-adjacent material, internal URLs | Local, gitignored workspace only | **Forbidden** | Aggregates or hashes/IDs only, after review and redaction. |
| **Confidential-prohibited** | Customer documents, personal data, credentials, contracts, regulated data, anything under NDA | **Nowhere** in this project | **Forbidden** | Never; use a minimal synthetic reproduction instead. |

If a document's class is unclear, treat it as **internal**; if it may be
confidential, stop and use a synthetic reproduction.

## 2. Public synthetic data

Public data must be synthetic or properly licensed. It must not contain:

- customer or employer names, personal names, contact details, or user IDs;
- real internal metrics, real incident details, tickets, or meeting text;
- internal hostnames, IP addresses, URLs, file shares, or absolute local paths;
- secrets, tokens, keys, certificates, or `.env` content;
- text copied from a confidential document, even if paraphrased.

Public cases follow the [case card](../benchmarks/case-design.md#3-case-card)
and require:

| Field | Requirement |
| --- | --- |
| `doc_id` | Stable `PUB-*` ID. |
| `path` | Repository-relative; no absolute path, `..` traversal, or private reference. |
| `split` | `public` for published cases. |
| `case_type` | `standard`, `clean_control`, or `adversarial`. |
| `provenance` | `source` (`synthetic`, `human`, `ai_draft_human_edited`, `licensed_third_party`), author/role, created date, notes. |
| `license` | SPDX identifier; public case text and docs use `CC-BY-4.0`. |
| `known_findings` | Ground truth, including absence findings; empty for a clean control. |

License split: code, runner, scripts, and the vendored `tech_deai` prototype are
Apache-2.0 (`LICENSE`); documentation and synthetic case text are CC-BY-4.0
(`LICENSE-docs`). The full dependency and vendor inventory is in
[LICENSE-INVENTORY.md](LICENSE-INVENTORY.md). Third-party text requires its
original license and attribution recorded in `provenance`. AI-drafted text
records the model family and human edit step; numbers in synthetic cases are
illustrative and marked as such.

## 3. Internal data

Internal data may be used only in a local, gitignored workspace. It must not
enter CI, shared logs, PRs, issues, commits, release artifacts, or third-party
services.

Rules:

- Keep private seeds under `benchmark/private/` with a local-only
  `manifest.local.json`; the directory is gitignored and must stay untracked.
- Do not run private material in CI or in any workflow that uploads artifacts.
- Do not paste private text, titles, paths, or excerpts into an issue, PR, commit
  message, review comment, or chat.
- Do not send private material to an LLM, embedding service, or external API
  without data-owner approval for that specific use and an appropriate privacy
  mode. The default is local-only. Local reports may be kept; shared output must
  be redacted to hashes, IDs, counts, verdicts, and rule IDs.

## 4. Confidential-prohibited data

Confidential-prohibited data must not enter the repository, tool runs, CI,
logs, prompts, model context, or any external service. This includes customer
documents, personal data, credentials, contracts, and regulated material.

If confidential material is encountered:

1. Stop the run; do not save or paste the content.
2. Do not copy it into a fixture, issue, PR, or benchmark case.
3. Reproduce the defect with a minimal synthetic document.
4. Report the incident to the maintainer through the private security channel
   described in [SECURITY.md](../../SECURITY.md).

## 5. Reports, logs, and artifacts

Shareable reports and artifacts keep only non-identifying material:

- `document.sha256`, `run.input_sha256`, `report_id`, `run_id`;
- rule IDs, fact IDs, dimension/status, severity, counts, verdict, and timestamps;
- aggregate benchmark results with `n`, not per-case private text.

Before sharing or publishing, redact `document.path` and `document.title`; span
text, quotes, evidence text, and source locators; ledger fact text and section
paths; and any file name, URL, hostname, ticket, or person that could identify
the source. Local reports and ledgers contain document text by design; that does
not make them public, and they must not be committed when built from internal or
confidential material.

CI and application logs must not print document content, private paths, or
private titles. A CLI summary that prints a path is intended for local use only;
do not run it on private material in a shared CI log.

## 6. Contributor privacy attestation

Every contributor states the following in the pull request description. The PR
template checkbox is a quick check, not the full attestation:

```text
Privacy and provenance attestation

I attest that:
1. I have the right to contribute this material.
2. It contains no confidential, customer, personal, or internal data.
3. Fixtures and benchmark cases are synthetic or properly licensed, and their
   provenance is recorded.
4. I did not paste private documents, paths, titles, or excerpts into this PR,
   an issue, a commit, a log, or a third-party AI/LLM service.
5. I understand that privacy or license violations block merge and release, and
   that the material may be removed.
```

The attestation is in addition to the DCO `Signed-off-by` line. An agent or
automated review cannot make this attestation on a human contributor's behalf.

## 7. Enforcement

| Check | Command | Scope |
| --- | --- | --- |
| Tracked private paths, secrets, absolute local paths | `python3 scripts/check_privacy.py` | All tracked text files. |
| Public-release license and provenance gate | `python3 scripts/check_licenses.py --dist dist --require-deps` | Vendor NOTICE, public manifest licenses/provenance, untracked private data, and GPL/AGPL dependency markers. |
| Private directory is untracked | `git ls-files benchmark/private` | Must print nothing; also checked by `check_licenses.py`. |
| Public manifest validity | `uv run python benchmark/run.py --split public` | Rejects absolute paths, `..`, and private references. |
| Review privacy checklist | [REVIEW.md](REVIEW.md) §6 | Every PR. |

CI runs the privacy job on every pull request and the license job on every push
and pull request. The license gate inspects only public artifacts, so private-only
benchmark data is not read and cannot block the check. A failure is blocking. Do
not silence it with `continue-on-error`, path allowlists, or fixture rewrites that
hide the data.

## 8. Release and versioning

- Public releases may contain only public synthetic or properly licensed data.
  Release notes, SBOMs, logs, and artifacts must not contain internal or
  confidential material, private paths, or private case details.
- The vendored `tech_deai` prototype is Apache-2.0 under the project-owner
  authorization recorded in `NOTICE` for issue #11. A public release still
  requires the license gate to pass and the inventory to be current.
- Policy changes follow the normal PR process. A classification change that
  weakens privacy or license rules needs maintainer review and a sign-off record.
  This policy does not change the report schema; redaction remains operational
  until a redaction mode is implemented.

## 9. Incident response

If private data is committed or published:

1. Stop sharing. Notify the maintainer privately; do not open a public issue with
   the data, and rotate any exposed credential.
2. Remove the material and assess whether history or artifacts contain it; rewrite
   only with maintainer approval and record the decision.
3. Add a regression check or fixture that prevents recurrence.

The repository is not a safe place for confidential material, even in a private
fork. Use synthetic reproductions for all public work.
