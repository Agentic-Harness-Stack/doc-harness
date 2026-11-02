# Agent runtime design (v0.2)

> Status: planned for v0.2; not implemented. CLI and MCP must share one
> application path (decision D1, tracked in #23); the recommended walking
> skeleton is D10 in #23.

The v0.1 engine is a single function. v0.2 introduces a typed, resumable
runtime for long documents and multi-role audits — without turning the project
into a multi-agent demo.

## State machine

```text
ingest → profile → ledger → diagnose → argue → genre → propose → verify → report
```

| Phase | Input | Output | Failure / stop |
|---|---|---|---|
| ingest | file | blocks, text, spans | parse error → report `not_audited` |
| profile | doc | genre, audience, purpose, mandatory elements | unknown genre → `needs_human` |
| ledger | text | facts, claims, evidence links | no facts → skip fact findings, not "pass" |
| diagnose | doc + ledger | candidate issues | budget exceeded → partial report |
| argue | claims + findings | L3 proposals, steelman, counterargument | ambiguity → `needs_human` |
| genre | profile + doc | required-element findings | section-scope handled |
| propose | L3 proposals | change proposals | never applies automatically |
| verify | source + proposal | fidelity diff, over-edit check | fact drift → reject |
| report | all | AuditReport | schema validation |

## Roles

| Role | Can | Cannot |
|---|---|---|
| Profile agent | classify genre/audience/purpose | invent required elements |
| Ingest agent | parse blocks/tables/comments | silently drop unsupported content |
| Ledger agent | extract facts/claims/spans | judge truth by itself |
| Diagnostician | find issues | rewrite |
| Argument auditor | judge claim-evidence, roadmap, L3 | delete author thesis |
| Genre auditor | check contract | require whole-doc elements from a section |
| Style auditor | diagnose AI-era signals | decide verdict alone |
| Adversarial critic | find residual tells/over-editing | approve its own rewrite |
| Fidelity auditor | veto fact drift | rewrite |
| Reader advocate | test decision/actionability | judge prose quality |
| Report writer | render report | change findings |

## Contracts

All handoffs will use typed Pydantic objects from `doc-harness-contracts`.
Implemented today: `AuditReport`, `Issue`, `Span`, `L3Proposal`, `DocumentInfo`,
`EngineInfo`, `Verdict`, `Dimension`, `NeedsHuman`, `Evidence`, `Artifact`.

Planned: `DocumentProfile`, `FactLedger`, `ClaimGraph`, `ChangeLog`. `Issue` is
the current finding type; a separate `Finding` model is not implemented. Do not
treat planned contracts as available until they are in the package and schema.

## Hard constraints

- `fact_fidelity = not_audited` cannot produce `pass` (v0.2 contract; v0.1 uses
  `not_applicable` and does not block `pass` yet).
- A P0 issue must have evidence and a span (v0.2 contract; v0.1 outline P0 is a
  known exception tracked in #4).
- L3 must have a steelman, counterargument, facts-to-preserve, and sign-off; the
  sign-off trust model is decision D4.
- Audit and rewrite are separate; the auditor cannot apply its own proposal.
- Budget, retries, timeouts, and degradation are explicit and reported.
