# Architecture overview

Doc-Harness is a four-layer system. v0.1 implements the deterministic engine and
a thin CLI; the runtime, MCP, and editor integrations are planned.

```text
1. Engine        deterministic contracts + rules + report
2. Agent runtime  state machine + roles + human sign-off (v0.2+)
3. MCP server     read-only tools + proposal tool (v0.2)
4. Skill / CLI    thin entry points, no business logic
```

## v0.1 engine

```text
document
  │ ingest (docx/md/txt)
  ▼
deterministic rules
  │  - roadmap/plan executability
  │  - outline detection
  │  - AI-era writing signals (diagnostic only)
  │  - genre required elements
  ▼
AuditReport (Pydantic)
  │
  ├── issues with span/evidence/severity/confidence
  ├── L3 proposals (steelman + sign-off)
  └── limitations / needs_human
```

## Design constraints

- **Deterministic first.** LLM judges are optional and never the source of truth.
- **Audit/rewrite separation.** The engine never edits source files by default;
  an explicit authorized apply is the only write path (D12).
- **L3 is a proposal.** Deletion/replacement requires human sign-off.
- **Typed contracts.** Pydantic models are the single source; JSON Schema is generated.
- **Facts are invariant.** Numbers, dates, units, sources, negations, and risks are protected.

## What v0.1 does not do

- It does not audit factual accuracy. `fact_fidelity` is `not_applicable` in
  single-document mode.
- It does not use an LLM.
- It does not provide an MCP server, runtime, or editor integrations.
- It does not claim a public quality benchmark or "state of the art"; the public
  suite is a synthetic smoke case.
