# CLI reference (v0.1)

```text
doc-harness --version
doc-harness audit <file> [options]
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

## Exit codes

| Code | Meaning |
|---:|---|
| 0 | audit: pass / warn; diff: no hard drift |
| 1 | audit: fail without a required sign-off; diff: hard drift (P0/P1) |
| 2 | input error |
| 4 | internal error |
| 5 | audit: fail with a required sign-off, or `needs_human` |

## Planned (v0.2)

`benchmark`, `mcp` subcommands; HTML/SARIF output; `--fail-on`.
