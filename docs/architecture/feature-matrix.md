# Feature matrix

Release slices (D10): **v0.2.0-beta** = diff + ledger-lite + roadmap/one argument rule + CLI + 10 cases; **v0.2.0** = claim graph + MiniCheck + genre + LLM argument/L3 + proposal-first rewrite assist + MCP + 30 cases; **v0.3.0** = 300 cases + Word/Feishu/editor integrations + domain packs + enterprise.

Status by release. "Current" means implemented and tested; "next" means designed
and scheduled; "later" means not committed.

| Dimension | v0.1 current | v0.2 next | v0.3 later |
|---|---|---|---|
| Input formats | DOCX/MD/TXT/HTML writable; PDF read-only, not implemented (`E_FORMAT_READ_ONLY`); PPTX/XLSX/all other suffixes rejected (`E_UNSUPPORTED_FORMAT`) | PDF read-only audit/ingest adapter | no PPTX/XLSX; no new slide/spreadsheet scope |
| Fact & evidence | `fact_fidelity=not_applicable`; no claim audit | claim ledger, numbers/dates/units/negation, MiniCheck/ProvenanceGuard adapter, cross-section consistency | source quality/freshness, citation-claim alignment, claim-graph extensions |
| Argument & decision | roadmap executability, outline/plan smell, L3 proposal | claim-evidence graph, plan-diagnosis contradiction, empty-advice detection, steelman | multi-role red team, domain argument packs |
| Genre & reader task | required elements, outline detection | versioned genre profiles, section scope, waivers, reader-task tests | cross-chapter contracts, domain packs |
| AI-era writing | word/syntax/structure/cognitive signals, context suppression, co-occurrence | dosage + genre baseline + author baseline | discourse-level diagnosis, voice preservation |
| Readability & IA | sentence/paragraph rhythm, scanability heuristics (scores only; no issues) | section function, heading paths, decision path | cognitive load, layout-aware |
| Report contract | typed report, L3, needs_human, limitations | schema v2 (engine v0.2): coverage/policy/run, span block IDs, issue lifecycle, change log, CI baseline, SARIF | multi-tenant audit trail, enterprise retention |
| Rewrite & apply | no automatic rewrite; source unchanged | proposal/redline; L1 `--apply-safe --yes` opt-in with backup+rollback; L2/L3 signed apply; DOCX copy with Track Changes | Word/Feishu/editor apply |

## Severity rules

- **P0**: blocks delivery or decision; must be fixed or signed off. P0 cannot be
  triggered by AI-tell signals alone.
- **P1**: should be fixed before external use.
- **P2**: diagnostic or optional.

## Document families

Families use `F1–F4` to avoid collision with the `D/L0–L4` diagnostic layers and
the `D1–D11` design decisions.

- **F1**: technical proposal / architecture.
- **F2**: white paper / analysis.
- **F3**: decision material / review / standard / PRD.
- **F4**: weekly / minutes / email / discussion.

## v0.1 honesty

v0.1 is a deterministic scanner adapter with a typed report, not a five-dimension
semantic audit engine. It does not audit facts, call an LLM, or rewrite source
files.

Input scope (D13): `.docx`, `.md`, `.txt`, `.html` are writable; PDF is read-only
audit but its adapter is **not implemented in v0.1**; PPTX/XLSX are not supported.
Unsupported extensions return `E_UNSUPPORTED_FORMAT` (exit 2); PDF returns
`E_FORMAT_READ_ONLY` (exit 2). Nothing is silently skipped, and no PPTX/XLSX
parser or dependency is in the core. Rewrite assist is proposal-first: default
`rewrite` writes nothing; L1 apply is explicit; L2/L3 require a signed apply.
