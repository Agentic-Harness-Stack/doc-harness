# doc-harness-audit

Audit-first engine for Chinese technical documents.

```bash
doc-harness audit examples/quickstart/sample.md --genre architecture
```

v0.1 is deterministic: it reuses a vendored rule scanner, emits a typed
`AuditReport`, and never rewrites the source. Fact ledger, LLM judges, MCP and
integrations are planned.

See the repository README for the product positioning and the v0.2 roadmap.
