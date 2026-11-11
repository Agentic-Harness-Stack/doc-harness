# CLI reference (v0.1)

```text
doc-harness --version
doc-harness audit <file> [options]
doc-harness ledger <file> [options]
doc-harness diff <source> <rewrite> [options]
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
| 1 | audit: fail without a required sign-off; diff: hard drift (P0/P1) |
| 2 | input error, including `E_INPUT_NOT_FOUND`, `E_UNSUPPORTED_FORMAT`, and `E_FORMAT_READ_ONLY` |
| 4 | internal error |
| 5 | audit: fail with a required sign-off, or `needs_human` |

## Planned (v0.2)

`benchmark`, `mcp` subcommands; HTML/SARIF output; `--fail-on`.

Planned rewrite commands follow the command-level defaults in D12:

| Command | Default output | Writes source? |
|---|---|---|
| `review` | audit findings only | no |
| `rewrite` | proposal/redline | no |
| `fix` | complete revised copy + diff + change summary + fact-drift report | no; original unchanged |
| `fix --in-place` | explicit apply after confirmation + backup | yes for Markdown/TXT; HTML apply is fail-closed with `E_HTML_APPLY_PENDING`; DOCX is copy-only and refused with `E_DOCX_IN_PLACE`; L2/L3 require a signed apply |
| `diff` | read-only fact-drift report | no |

CI `check` uses the `review` behavior: audit only, no source writes.
