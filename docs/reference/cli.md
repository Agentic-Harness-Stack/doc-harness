# CLI reference (v0.1)

```text
doc-harness --version
doc-harness audit <file> [options]
doc-harness ledger <file> [options]
doc-harness diff <source> <rewrite> [options]
doc-harness facts <file> [--json PATH]
doc-harness claims <file> [--json PATH]
doc-harness review <file> [options]
doc-harness truth <file> [options]
doc-harness rewrite <source> --candidate <file> [options]
doc-harness apply <source> --candidate <file> --signoff <file> [options]
doc-harness signoff --draft-sha256 <sha> --source-sha256 <sha> --verification-sha256 <sha> --candidate-sha256 <sha> --principal <id> --expires-at <rfc3339> --out <file>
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

Format validation runs before extraction for `audit`, `ledger`, `diff`, `facts`,
`claims`, `review`, `truth`, `rewrite`, and `apply`, and the extractor repeats the check. See the [format matrix](formats.md) for the full
scope, messages, and design constraints.

## Exit codes

| Code | Meaning |
|---:|---|
| 0 | audit: pass / warn; ledger: extracted; diff: no hard drift; truth: no `--fail-on` hit |
| 1 | audit: fail without a required sign-off; diff: hard drift (P0/P1); truth: a `--fail-on` severity was hit |
| 2 | input error, including `E_INPUT_NOT_FOUND`, `E_UNSUPPORTED_FORMAT`, and `E_FORMAT_READ_ONLY` |
| 4 | internal error |
| 5 | audit: fail with a required sign-off, or `needs_human` |

## Read-only graphs and review

`facts` writes the Fact v2 slot graph; `claims` writes the claim/evidence graph.
`review` combines audit, facts, and claims. All accept `--json PATH` and never
write the source. `review --lead-packet PATH` writes a read-only LeadPacket
Markdown handoff; combine it with `--truth` to include grounding state. Without
truth, the packet explicitly says the truth report was not supplied.

`rewrite SOURCE --candidate FILE` verifies an external rewrite, returns a plan
plus in-memory draft, and reports fact/claim drift. It accepts `--json PATH` and
`--markdown PATH`; it never writes the source.

## Truth / grounding

`truth` is a read-only grounding and internal-consistency report. It does not
verify external truth, call an LLM, use the network, or write the source.

| Option | Meaning |
|---|---|
| `--candidate PATH` | external candidate rewrite; surface protected fact/claim drift (T8) |
| `--json PATH` | write the full `TruthReport` |
| `--markdown PATH` | write a Markdown truth report |
| `--format json\|markdown` | stdout format when no output path is given (default `json`) |
| `--fail-on P0\|P1\|P2` | repeatable opt-in gate; default is read-only with exit 0 |
| `--as-of DATE` | recorded evaluation baseline; not used by the current checks |

The deterministic slice covers T1 same-metric numeric conflict, T2 reversed
ranges and share percentages, T3 full-year impossible dates (canonicalizer plus
text fallback), and T8 source-side fact/claim drift, blocked verification, new
claims, and over-editing. T4–T7 are reported as `not_audited`, not silently
passed; T8 is `skipped` without `--candidate` and `partial` when a candidate is
evaluated. `review --truth` adds the same report under the `truth`
key. A clean report would require all checks audited; with T4–T7 not_audited,
`truth` reports `review` even when there are no findings. A clean report still
would not mean the document is true.

## Signed apply

`apply` writes only after rewrite verification and a validated `SignoffRecord`
bound to the source, draft, verification, candidate, scope, and expiry. The
signoff is HMAC-SHA256 authenticated with `DOC_HARNESS_SIGNOFF_KEY`.

| Option | Meaning |
|---|---|
| `--candidate PATH` | external rewrite to verify before apply |
| `--signoff PATH` | `SignoffRecord` JSON |
| `--output PATH` | copy destination; default `<name>.fixed<suffix>` |
| `--in-place` | explicit source write after signed signoff and verified backup; cannot combine with `--output` |
| `--json PATH` | write `ApplyResult`; must not alias an input or output |

The default is a copy. DOCX writes a copy with Track Changes and refuses
`--in-place` (`E_DOCX_IN_PLACE`); HTML apply is fail-closed
(`E_HTML_APPLY_PENDING`); unsupported formatting/structure fails closed.

## Not shipped

`benchmark`, `mcp`, HTML/SARIF output, and audit-level `--fail-on` are not v0.1
commands. `truth --fail-on` is a read-only opt-in gate.
