# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x | yes |
| < 0.1 | no |

## Reporting a vulnerability

Use GitHub private vulnerability reporting ("Report a vulnerability" on the
Security tab). Do not open a public issue with exploits, private documents, or
customer data.

We aim to acknowledge within 72 hours and provide a remediation plan within
7 days for confirmed issues.

## Scope

Documents are untrusted input. Relevant classes:

- zip bombs / decompression bombs in DOCX;
- XXE / external entities in XML parsing;
- macros, OLE objects, external relationships;
- path traversal and arbitrary file reads;
- prompt injection via document text, comments, or hidden text;
- data exfiltration through MCP tools or cloud LLM calls;
- dependency and supply-chain issues.

v0.1 is local-only and deterministic; it does not call an LLM or the network.
