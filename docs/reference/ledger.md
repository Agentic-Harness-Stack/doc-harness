# Fact ledger (ledger-lite)

Status: implemented deterministic surface; part of the v0.2.0-beta scope in
[ROADMAP.md](../../ROADMAP.md). A ledger records **what the document says**. It
does not judge whether a fact is true, current, or well sourced.

Related: [report contract](contracts.md) · [rule registry](rules.md) ·
[data policy](../process/DATA-POLICY.md).

## Commands

```bash
# Print JSON (default stdout format)
uv run doc-harness ledger examples/quickstart/sample.md

# Print a Markdown table
uv run doc-harness ledger examples/quickstart/sample.md --format markdown

# Write both artifacts; no stdout summary
uv run doc-harness ledger examples/quickstart/sample.md \
  --json /tmp/ledger.json --markdown /tmp/ledger.md
```

| Flag | Meaning |
| --- | --- |
| `--json PATH` | Write the full `FactLedger` JSON. |
| `--markdown PATH` | Write the Markdown ledger table. |
| `--format json\|markdown` | stdout format when no output flag is given. Default `json`. |

Exit codes: `0` success, `2` input file not found, `4` extraction failure. The
`ledger` subcommand only extracts; it does not emit findings and its exit code
does not depend on fact quality.

To run the six deterministic ledger rule families and include them in an audit
report, use:

```bash
uv run doc-harness audit examples/quickstart/sample.md --ledger --json /tmp/report.json
```

`--ledger` adds ledger findings and marks `fact_fidelity` coverage as `partial`.
That is an extraction scope marker, not a truth or source-quality audit.

## FactLedger

| Field | Type | Meaning |
| --- | --- | --- |
| `schema_version` | `str` | Ledger schema version; currently `1.0.0`. |
| `ledger_id` | `str` | UUID4 for this ledger run. Not stable across runs. |
| `created_at` | `str` | ISO-8601 UTC timestamp. Not stable across runs. |
| `document` | `DocumentInfo` | Path, title, genre, SHA-256, character count, language. |
| `facts` | `list[Fact]` | Extracted facts, sorted by `(span.start, span.end, type)`. |
| `counts` | `dict[str, int]` | Count per fact type; keys are sorted. |
| `limitations` | `list[str]` | Machine-readable limitations for this ledger. |

The returned `DocumentInfo` currently sets `genre="unknown"`, `language="zh-CN"`,
and leaves `audience`/`purpose` at their defaults. `title` is the first Markdown
heading, or the file stem. `sha256` is the SHA-256 of the extracted text.

## Fact

| Field | Type | Meaning |
| --- | --- | --- |
| `fact_id` | `str` | Stable ID for the extracted mention; see below. |
| `type` | enum | `number`, `date`, `unit`, `percentage`, `range`, `negation`, `modality`, `condition`, `source`. |
| `text` | `str` | Exact source slice covered by `span`. |
| `normalized` | `str` | Comparison form used by rules (unit, canonical date, marker prefix, source kind). |
| `span` | `Span` | Source anchor; `span.text` equals `text`. |
| `source` | `Source` | Sentence-local source attachment. |
| `protected` | `bool` | Default `true`; facts are candidates for preservation during rewrite/diff work. |
| `note` | `str` | Ambiguity note, e.g. relative date or double negation. |

### Fact types

| Type | Extracted from | Notes |
| --- | --- | --- |
| `number` | Numeric tokens with an optional trailing unit. | `normalized` is `"<value> <unit>"`; the same mention also produces a `unit` fact when a unit is recognized. |
| `percentage` | Number followed by `%` or `％`. | `normalized` is `"<value>%"`; a separate `unit` fact is also emitted. |
| `range` | `a-b`, `a–b`, `a~b`, `a至b`, `a到b`, with an optional unit. | Endpoint semantics are not resolved; `note` asks for a human check when a unit is present. |
| `unit` | Recognized time, size, rate, money, count, and percentage units. | Units are emitted as their own facts for drift checks. |
| `date` | Absolute dates (`YYYY-MM-DD`, `YYYY年M月D日`, `M月D日`, quarters) and relative dates. | Ambiguous or relative dates carry a `note`. `normalized` is canonical or `relative:<text>`. |
| `negation` | Negation words and double-negation patterns. | Double negation sets `note="double negation: scope needs a human check"`. |
| `modality` | `必须`, `应当`, `可以`, `建议`, `计划`, `预计`, and similar. | Normalized with a `modality:` prefix. |
| `condition` | `如果…`, `若…`, `当…时`, `在…情况下`, `前提是…`. | Attachment is not resolved; `note` asks for a human check. |
| `source` | URLs, `[n]` citations, `来源：…` labels, `据…显示`, and vague-source phrases. | Source is attached sentence-locally. |

### Source

| Field | Type | Meaning |
| --- | --- | --- |
| `kind` | enum | `none`, `inline`, `document`, `url`, `citation`, `attribution`, `vague`. |
| `locator` | `str` | URL, citation marker, report label, or attribution text. |
| `note` | `str` | Set for vague sources (`unlocatable attribution`). |

The extractor currently emits `none`, `url`, `citation`, `document`,
`attribution`, and `vague`. `inline` is reserved by the contract but not emitted
by ledger-lite.

### Span

`Span.start`/`Span.end` are code-point offsets into the extracted text and
`Span.text` is the exact slice. Ledger spans also carry:

- `paragraph`: 1-based blank-line paragraph index;
- `section` and `section_path`: Markdown heading ancestry, including the heading;
- `quote_hash`: first 16 hex characters of SHA-256 over the exact quote;
- `span_quality`: currently `degraded` for every ledger fact.

Ledger-lite does not yet attach block IDs, intra-block offsets, table cells, or
`exact` spans. Block-aware anchoring belongs to the audit engine's ingest path;
the ledger ingests blocks but does not map facts back to them. A ledger fact
without a usable quote should be treated as unattached, not as evidence of
absence.

## fact_id stability

A fact ID is:

```text
F-<sha256("<type>|<normalized>|<start>|<end>|<text>")[:16]>
```

Consequences:

- **Stable** for the same extracted mention in the same text: repeated runs on an
  unchanged file produce identical IDs (covered by
  `test_fact_ids_are_stable_across_runs`).
- **Offset-sensitive.** Editing text before a fact changes `start`/`end`, so the
  ID changes even when the fact text is unchanged. A quote hash is the better
  drift check when offsets move. The ID is not a cross-document identity: match facts
  by `type` + `normalized` (+ context), not by `fact_id` alone.
- **Not a truth or canonical-entity identifier.** Re-normalization or a rule
  change can change `normalized` and therefore the ID.

`ledger_id`, `created_at`, and file path are run/document metadata and are never
part of `fact_id`.

## Extraction scope and limitations

The extractor is deterministic, local, and LLM-free. It does not use the network.
It records explicit mentions only.

Known limitations:

- It does not verify truth, freshness, completeness, or source quality.
- It does not resolve pronouns, implicit citations, cross-section references, or
  claims that span multiple sentences.
- Source attachment is sentence-local. A source in another section or an implicit
  citation may be missed.
- Extraction is heuristic. Version numbers, identifiers, ordinals, and example
  values can produce noise; Chinese and English unit forms are only partially
  covered.
- Repeated mentions are separate facts. The ledger does not deduplicate or build
  a claim graph.
- `span_quality` is `degraded`; there are no exact block/table anchors yet.
- The document is assumed to be `zh-CN`. Mixed-language documents may degrade.
- The ledger contains document text, source locators, and quotes. Treat it as
  sensitive as the source and never commit an internal or confidential ledger.

The six `DH-FACT-*` families are listed in [rules.md](rules.md#fact-fidelity);
they are conservative review candidates, not truth verdicts.

Ledger-only findings are limited to P1/P2. They must not be described as
precision/recall results or as evidence that a document is factually correct.

The proposed 30-case expectation matrix is in
[ledger-30-case-matrix.md](ledger-30-case-matrix.md). Its Expected column is
agent-recorded; humans may override; it is **not** an accepted gate result.
