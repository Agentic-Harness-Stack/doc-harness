# Rule registry

`packages/doc-harness-audit/src/doc_harness/audit/rules/registry.json` is the
single catalog for rule metadata and stable IDs. Every `issue.rule_id` emitted by
the audit engine or the ledger resolves through it. The loader honors
`DOC_HARNESS_RULES_REGISTRY` when an override is needed for local experiments.

Related: [report contract](contracts.md) · [fact ledger](ledger.md) ·
[rule authoring guide](../guides/rule-authoring.md).

## ID format

```text
DH-<DIM>-<CAT>-<NNN>
```

- `DIM`: `FACT` (fact fidelity), `AI` (AI tells), `ARG` (argument), `GEN` (genre).
- `CAT`: rule family, e.g. `NUM`, `DATE`, `UNIT`, `NEG`, `SRC`, `SPAN`, `SYN`,
  `LEX`, `STRUCT`, `META`, `TRANS`, `ROAD`, `OUTLINE`, `REQ`.
- `NNN`: zero-padded sequence, unique within the dimension/category pair.

IDs are never reused. Retired IDs go into `retired_ids`; the validator rejects
any active rule that reuses one. The `rule_id` in a report is always a stable ID,
never a scanner pattern name or word-list category.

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
| `fixtures` | At least one `positive` and one `negative` repository-relative path for active rules. |
| `false_positive_note` | Known cases where the rule should not fire. Must be non-empty. |
| `docs_url` | Documentation anchor for the rule; the anchor must exist in this file. |

Registry-level keys:

| Key | Meaning |
| --- | --- |
| `schema_version` | Registry schema version; currently `1.0.0`. |
| `id_pattern` / `id_regex` | Human-readable and enforced ID syntax. |
| `retired_ids` | IDs that must never be reused by an active rule. |
| `rules` | Array of rule objects. |
| `legacy_patterns` | Historical pattern or `category:<name>` to stable-ID mapping. |

## Lifecycle

`proposed -> active -> deprecated -> retired`

- `active` rules need positive and negative fixtures, a non-empty false-positive
  note, and a docs anchor.
- `deprecated` rules stay resolvable but should not be added to new behavior.
- `retired` rules keep their IDs and may move to `retired_ids`; they cannot be
  reused.

## Catalog (45 active rules)

Layers are the default report layer; severity is the default severity. Rules may
emit a different effective severity when context requires it.

### Fact fidelity
#### DH-FACT-NUM-001
数值事实缺少来源或口径 · L2 · P1
#### DH-FACT-DATE-001
日期模糊或缺少年份/精确日期 · L2 · P2
#### DH-FACT-UNIT-001
同一指标的单位不一致 · L2 · P1
#### DH-FACT-NEG-001
否定范围不清 · L2 · P1
#### DH-FACT-SRC-001
来源缺失或归因模糊 · L2 · P1
#### DH-FACT-SPAN-001
事实缺少可用定位锚点 · L2 · P2
#### DH-FACT-NUM-002
同一指标出现不同数值 · L2 · P1
#### DH-FACT-RANGE-001
区间上下界颠倒 · L2 · P1
#### DH-FACT-PCT-001
占比/覆盖率超出合理范围 · L2 · P1
#### DH-FACT-DATE-002
完整年月日非法 · L2 · P1
#### DH-FACT-REWRITE-001
候选改写事实/证据漂移或验证阻断 · L2 · P1
#### DH-FACT-CLAIM-001
候选改写丢失 claim 证据 · L2 · P1

### Argument
#### DH-ARG-ROAD-001
不可执行的计划/路线图 · L4 · P0

### Genre
#### DH-GEN-OUTLINE-001
提纲/工作稿，不是成稿 · D · P0
#### DH-GEN-REQ-001
体裁必需件缺失 · D · P1

### AI tells
#### DH-AI-SYN-001
否定式对比 · L2 · P2
#### DH-AI-SYN-002
递进式排比 · L2 · P2
#### DH-AI-SYN-003
冒号定义句 · L2 · P2
#### DH-AI-SYN-004
句尾伪深度 · L2 · P2
#### DH-AI-SYN-005
破折号插入 · L2 · P2
#### DH-AI-SYN-006
的字链 / 紧密偏正嵌套 · L2 · P2
#### DH-AI-SYN-007
名词化 · L2 · P2
#### DH-AI-SYN-008
被字句堆叠 · L2 · P2
#### DH-AI-SYN-009
一是/二是式机械列举 · L2 · P2
#### DH-AI-SYN-010
“真正的……是”定义句 · L2 · P2
#### DH-AI-SYN-011
空泛三段式/四字排比 · L2 · P2
#### DH-AI-LEX-001
宣传语 / 极致化表达 · L2 · P2
#### DH-AI-LEX-002
硬套话/黑话 · L1 · P2
#### DH-AI-LEX-003
软性抽象词 · L1 · P2
#### DH-AI-LEX-004
程式化过渡词 · L2 · P2
#### DH-AI-LEX-005
绝对化/夸张表达 · L2 · P2
#### DH-AI-LEX-006
口语化/黑话 · L1 · P2
#### DH-AI-STRUCT-001
正确废话 · L4 · P2
#### DH-AI-STRUCT-002
过度拔高 · L4 · P2
#### DH-AI-STRUCT-003
万能增益句 · L4 · P2
#### DH-AI-STRUCT-004
空泛支撑句 · L4 · P2
#### DH-AI-STRUCT-005
因果过度顺滑 · L4 · P2
#### DH-AI-STRUCT-006
本质化断言 · L4 · P2
#### DH-AI-STRUCT-007
“随着……发展”铺垫 · L3 · P2
#### DH-AI-STRUCT-008
泛化意义附着 · L2 · P2
#### DH-AI-META-001
强调式元叙述 · L2 · P2
#### DH-AI-META-002
节前预告式元叙述 · L2 · P2
#### DH-AI-META-003
自证式元叙述 · L2 · P2
#### DH-AI-SRC-001
模糊归因 · L1 · P2
#### DH-AI-TRANS-001
翻译腔 · L2 · P2

## Legacy mapping

`legacy_patterns` maps historical vendor pattern names and word-list category
groups to stable IDs. Resolution order is:

1. exact rule ID;
2. `legacy_patterns[pattern]`;
3. `legacy_patterns["category:<name>"]`;
4. an unregistered fallback that preserves the original pattern and tags the
   issue with `unregistered`.

| Legacy key | Stable ID |
| --- | --- |
| `negation_contrast` | `DH-AI-SYN-001` |
| `not_only_also` | `DH-AI-SYN-002` |
| `colon_definition` | `DH-AI-SYN-003` |
| `pseudo_depth` | `DH-AI-SYN-004` |
| `em_dash` | `DH-AI-SYN-005` |
| `de_chain` | `DH-AI-SYN-006` |
| `nominalization` | `DH-AI-SYN-007` |
| `passive_stack` | `DH-AI-SYN-008` |
| `enumerative_ism` | `DH-AI-SYN-009` |
| `true_definition` | `DH-AI-SYN-010` |
| `empty_parallel` | `DH-AI-SYN-011` |
| `slogan` | `DH-AI-LEX-001` |
| `category:banned` | `DH-AI-LEX-002` |
| `category:soft` | `DH-AI-LEX-003` |
| `category:transition` | `DH-AI-LEX-004` |
| `category:booster` | `DH-AI-LEX-005` |
| `category:informal` | `DH-AI-LEX-006` |
| `correct_nonsense` | `DH-AI-STRUCT-001` |
| `over_elevation` | `DH-AI-STRUCT-002` |
| `vague_gain` | `DH-AI-STRUCT-003` |
| `empty_support` | `DH-AI-STRUCT-004` |
| `over_smooth` | `DH-AI-STRUCT-005` |
| `essence_claim` | `DH-AI-STRUCT-006` |
| `with_development` | `DH-AI-STRUCT-007` |
| `generic_significance` | `DH-AI-STRUCT-008` |
| `emphasis_meta` | `DH-AI-META-001` |
| `section_meta` | `DH-AI-META-002` |
| `category:meta` | `DH-AI-META-003` |
| `category:vague_attribution` | `DH-AI-SRC-001` |
| `translationese` | `DH-AI-TRANS-001` |
| `roadmap_template` | `DH-ARG-ROAD-001` |
| `outline_mode` | `DH-GEN-OUTLINE-001` |
| `genre_required_element` | `DH-GEN-REQ-001` |

Legacy keys are compatibility aliases only. New rules must use a `DH-*` ID, and
a legacy key must not reuse an active rule ID.

## Adding or changing a rule

Follow the [rule authoring guide](../guides/rule-authoring.md). A rule change is
mergeable only with:

- a positive and a negative fixture under `packages/doc-harness-audit/tests/`;
- an expected span, severity, and rule ID (P0 requires span and evidence; P1
  requires a usable span; P2 may degrade);
- a non-empty false-positive note explaining when the rule must **not** fire;
- a regression test, or a fixture-backed registry test for scanner rules;
- a benchmark delta or an explicit no-public-case-change baseline;
- a docs anchor at `docs/reference/rules.md#<lowercase-id>`.

AI-tell signals are diagnostic. They cannot become P0 on their own, and a style
signal must not decide the verdict by itself.

## Validation

```bash
uv run python scripts/check_rules.py
uv run pytest packages/doc-harness-audit/tests/test_registry.py -q
```

`check_rules.py` enforces unique IDs, ID syntax, required metadata, fixture
existence, non-empty false-positive notes, no retired-ID reuse, and legacy
targets that resolve to a registered rule. CI runs the same command. Registry
rules whose positive fixture is under `tests/fixtures/rules/` are also exercised
by the parametrized scanner test; fact-fidelity rules need explicit ledger tests.
