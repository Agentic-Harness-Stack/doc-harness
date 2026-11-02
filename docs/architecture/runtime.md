# Agent runtime design (v0.2)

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

All handoffs are typed Pydantic objects from `doc-harness-contracts`:
`DocumentProfile`, `FactLedger`, `ClaimGraph`, `Finding`, `L3Proposal`,
`ChangeLog`, `AuditReport`. No free-text handoff between roles.

## Hard constraints

- `fact_fidelity = not_audited` cannot produce `pass`.
- A P0 issue must have evidence and a span.
- L3 must have a steelman, counterargument, facts-to-preserve, and sign-off.
- Audit and rewrite are separate; the auditor cannot apply its own proposal.
- Budget, retries, timeouts, and degradation are explicit and reported.
