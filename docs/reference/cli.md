# CLI reference (v0.1)

```text
doc-harness --version
doc-harness audit <file> [options]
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

## Exit codes

- `0`: pass / warn
- `1`: fail (P0 or failed dimension)
- `2`: input error
- `4`: internal error
- `5`: blocking human sign-off

## Planned (v0.2)

`diff`, `ledger`, `benchmark`, `mcp` subcommands; SARIF output; `--fail-on`.
