# CLI reference (v0.1)

```text
doc-harness --version
doc-harness audit <file> [options]
doc-harness ledger <file> [options]
doc-harness diff <source> <rewrite> [options]
doc-harness facts <file> [options]
doc-harness claims <file> [options]
doc-harness review <file> [options]
doc-harness rewrite <source> --candidate <file> [options]
doc-harness signoff --draft-sha256 <sha> --principal <id> --expires-at <rfc3339> --out <file>
doc-harness apply <source> --candidate <file> --signoff <file> [options]
```

## audit options

| Option | Meaning |
|---|---|
| `--genre` | document genre; `auto` by default |
| `--audience` | repeatable audience role |
| `--purpose` | `decide/inform/comply/persuade/record/expand/review/unknown` |
| `--mode` | `quick/standard/deep` (v0.1 records mode; behavior is the same) |
| `--json PATH` | write the full AuditReport |
| `--markdown PATH` | write a Markdown report |
| `--validate` | validate the report against contracts |
| `--ledger` | also build the ledger-lite fact ledger and mark `fact_fidelity` as `partial` |

## ledger options

`ledger` extracts the fact ledger (numbers, percentages, dates, units, negations,
modalities, conditions, sources) without an LLM or network access. It writes to
stdout unless an output path is given.

| Option | Meaning |
|---|---|
| `--json PATH` | write the full `FactLedger` |
| `--markdown PATH` | write a Markdown ledger |
| `--format json\|markdown` | stdout format when no output path is given (default `json`) |

## diff options

`diff` compares explicit protected facts between a source document and a rewrite.
It is deterministic: no LLM calls, no network, and it never mutates either file.

| Option | Meaning |
|---|---|
| `--json PATH` | write the full DiffReport |
| `--markdown PATH` | write a Markdown drift report |
| `--format json\|markdown` | stdout format when no output path is given (default `markdown`) |

It compares numbers, percentages, dates, units, ranges, negations, modalities,
conditions, and sources, and checks whether roadmap/plan sections kept their
owner, dependency, acceptance, and stop/rollback markers.

## Input formats

| Format | Behavior |
|---|---|
| `.docx`, `.md`, `.txt`, `.html` | Accepted (writable document formats) |
| `.pdf` | Rejected with `E_FORMAT_READ_ONLY`; read-only audit is not implemented yet |
| `.pptx`, `.xlsx`, anything else | Rejected with `E_UNSUPPORTED_FORMAT` |

Format validation runs before extraction for `audit`, `ledger`, and `diff`, and
the extractor repeats the check. See the [format matrix](formats.md) for the full
scope, messages, and design constraints.

## Exit codes

| Code | Meaning |
|---:|---|
| 0 | audit: pass / warn; ledger: extracted; diff: no hard drift |
| 1 | audit: fail without a required sign-off; diff: hard drift (P0/P1); rewrite: blocked draft; apply: rejected or invalid sign-off |
| 2 | input error, including `E_INPUT_NOT_FOUND`, `E_UNSUPPORTED_FORMAT`, and `E_FORMAT_READ_ONLY` |
| 4 | internal error |
| 5 | audit: fail with a required sign-off, or `needs_human` |

## Read-only graph and review commands

`facts` writes the Fact v2 slot graph; `claims` writes the claim/evidence graph;
`review` combines audit, facts, and claims. All three accept `--json PATH` and
never write the source.

`rewrite SOURCE --candidate FILE` verifies an externally produced rewrite,
returns a plan plus in-memory draft, and reports fact/claim drift. It accepts
`--json PATH` and `--markdown PATH`; it never writes the source. Exit `1` means
the draft is blocked by verification.

## Signed apply

`apply` writes only after rewrite verification passes and the sign-off verifies
against the exact draft hash, source text hash, and expiry. The sign-off is
HMAC-SHA256 authenticated with `DOC_HARNESS_SIGNOFF_KEY`; no unsigned JSON is
accepted. `signoff` creates that record and refuses to run without the key.

| Option | Meaning |
|---|---|
| `--candidate PATH` | external rewrite to verify before apply |
| `--signoff PATH` | authenticated `SignoffRecord` JSON |
| `--output PATH` | copy destination; default `<name>.fixed<suffix>` |
| `--in-place` | explicit source write; requires a verified backup and cannot be combined with `--output` |
| `--json PATH` | write the `ApplyResult`; must not alias an input or the output |

The default is a copy: the source must remain byte-identical. In-place apply
creates a `<name>.bak-<timestamp><suffix>` backup, verifies it, then atomically
replaces the source. DOCX apply fails closed with
`E_DOCX_TRACK_CHANGES_PENDING` until the Track Changes adapter ships; see #98.
Output suffixes must match the source, so a Markdown draft cannot be written as
`.docx` or `.pdf`.

## Planned (v0.2)

`benchmark`, `mcp` subcommands; HTML/SARIF output; `--fail-on`; DOCX Track
Changes apply (#98). CI `check` uses the `review` behavior: audit only, no source
writes.
