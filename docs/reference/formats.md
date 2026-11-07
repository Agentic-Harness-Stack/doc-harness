# Input format matrix (v0.1)

Doc-Harness has a deliberately narrow, **document-only** scope (decision D13).
It does not parse slide decks or spreadsheets, and it never silently ignores an
unsupported file. Every input path is checked against the whitelist below before
extraction or audit.

## Matrix

| Format | Extensions | Read / audit | Write / apply | Status |
|---|---|---|---|---|
| Word document | `.docx` | yes | pending; DOCX apply fails closed until Track Changes ships (#98) | **Audit/rewrite; apply pending** |
| Markdown | `.md`, `.markdown` | yes | yes; `apply` writes a verified copy by default, `--in-place` is explicit | **Writable** |
| Plain text | `.txt`, `.text` | yes | yes; `apply` writes a verified copy by default, `--in-place` is explicit | **Writable** |
| HTML | `.html`, `.htm` | yes | yes; `apply` writes a verified copy by default, `--in-place` is explicit | **Writable** |
| PDF | `.pdf` | read-only audit/ingest only | **no** | **Not implemented**; read-only adapter planned for v0.2 |
| PowerPoint | `.pptx` | no | no | **Unsupported**; not planned for v0.2/v0.3 |
| Excel | `.xlsx` | no | no | **Unsupported**; not planned for v0.2/v0.3 |
| Anything else | any other suffix | no | no | **Unsupported** |

PDF is a read-only audit/ingest target, not a rewrite target. The adapter is
planned for v0.2 and is **not implemented in v0.1**. The CLI reports this
explicitly rather than pretending the file was audited.

## CLI behavior

Format validation runs before extraction for `audit`, `ledger`, `diff`,
`review`, `rewrite`, and `apply`.
Unsupported input exits with code `2` and a stable error code on stderr:

| Input | Error code | Exit | Message intent |
|---|---|---:|---|
| `.pptx`, `.xlsx`, unknown suffix | `E_UNSUPPORTED_FORMAT` | 2 | Name the rejected suffix, list the writable formats, and explain that PPTX/XLSX are not supported. |
| `.pdf` | `E_FORMAT_READ_ONLY` | 2 | Explain that PDF audit/ingest is read-only and not implemented yet, and that PDF has no rewrite/apply path. |

Examples:

```text
$ doc-harness audit deck.pptx
error[E_UNSUPPORTED_FORMAT]: unsupported document format '.pptx' for deck.pptx; supported writable formats are .docx, .md, .txt, .html. PDF is read-only audit (not implemented); PPTX/XLSX are not supported. Convert the file to a supported format and retry.

$ doc-harness audit report.pdf
error[E_FORMAT_READ_ONLY]: PDF input report.pdf is read-only and its audit/ingest adapter is not implemented yet (planned v0.2); PDF is never a rewrite/apply target. Convert the PDF to one of .docx, .md, .txt, .html to audit it today.
```

There is no fallback parser, no best-effort text dump, and no silent skip. A
missing supported file still returns `E_INPUT_NOT_FOUND` (exit 2); an internal
failure after validation keeps its existing error code (`E_AUDIT_FAILED`,
`E_LEDGER_FAILED`, or `E_DIFF_FAILED`, exit 4).

## Design constraints

- No PPTX/XLSX dependency or parser is added to the core.
- PDF support, when implemented, must stay read-only: no apply, no source write,
  and the report must label it read-only.
- Rewrite is command-level (D12): `review`, `rewrite`, and `diff` never write
  the source; `apply` defaults to a copy and only `--in-place` writes, after
  authenticated sign-off and a verified backup. DOCX is audit/rewrite-only until
  the Track Changes adapter ships (#98).
- The whitelist lives in one place, `doc_harness.audit.ingest.formats`, and is
  enforced again by the vendored extractor as a defensive check.

See also the [CLI reference](cli.md), the [feature matrix](../architecture/feature-matrix.md),
and D13 in the [system design decisions](../architecture/system-design-decisions.md).
