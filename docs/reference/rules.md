# Rule registry (v1)

`rules/registry.json` is the single catalog for rule metadata and stable IDs.
Every issue emitted by the audit engine or ledger resolves through it.

## ID format

```
DH-<DIM>-<CAT>-<NNN>
```

- `DIM`: `FACT` (fact fidelity), `AI` (AI tells), `ARG` (argument), `GEN` (genre).
- `CAT`: rule family, e.g. `NUM`, `DATE`, `SYN`, `LEX`, `META`, `ROAD`.
- `NNN`: zero-padded sequence, unique within the dimension/category pair.

IDs are never reused. Retired IDs go into `retired_ids`; the validator rejects
any active rule that reuses one.

## Rule fields

| Field | Meaning |
| --- | --- |
| `id` | Stable `DH-*` identifier emitted in `issue.rule_id`. |
| `name` | Human-readable rule name. |
| `dimension` | Contract dimension (`fact_fidelity`, `ai_tells`, `argument`, `genre`). |
| `layer` | `D`, `L4`, `L3`, `L2`, `L1`, or `L0`. |
| `severity` | Default issue severity (`P0`, `P1`, `P2`, `info`). |
| `status` | `active`, `deprecated`, or `retired`. |
| `version` | Rule version; bump on behavior or fixture changes. |
| `requires_llm` | Whether the rule needs an LLM judge. Deterministic rules are `false`. |
| `fixtures` | At least one `positive` and one `negative` path for active rules. |
| `false_positive_note` | Known cases where the rule should not fire. |
| `docs_url` | Documentation anchor for the rule. |

## Legacy mapping

`legacy_patterns` maps historical vendor pattern names (`negation_contrast`,
`roadmap_template`, …) and word-list category groups (`category:banned`, …) to
stable IDs. Resolution order is: exact ID, legacy pattern, `category:<name>`,
then an unregistered fallback that preserves the original pattern and tags the
issue with `unregistered`.

## Validation

```bash
python3 scripts/check_rules.py
```

The check enforces unique IDs, ID syntax, required metadata, fixture existence,
non-empty false-positive notes, no retired-ID reuse, and legacy targets that
resolve to a registered rule. CI runs the same command.
