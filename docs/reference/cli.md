# CLI reference (v0.1)

```text
doc-harness --version
doc-harness audit <file> [options]
doc-harness ledger <file> [options]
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
| `--ledger` | run ledger-lite and mark `fact_fidelity=partial` |

## ledger options

| Option | Meaning |
|---|---|
| `--json PATH` | write the `FactLedger` JSON contract |
| `--markdown PATH` | write a Markdown fact table |
| `--format json\|markdown` | stdout format when no output path is given |

## Exit codes

- `0`: pass / warn
- `1`: fail (P0 or failed dimension) without a required sign-off
- `2`: input error
- `4`: internal error
- `5`: fail with a required sign-off, or `needs_human`

## Planned (v0.2)

`diff`, `benchmark`, `mcp` subcommands; SARIF output; `--fail-on`; the remaining issue #7 ledger rules (DATE/UNIT/NEG/SRC/SPAN).
