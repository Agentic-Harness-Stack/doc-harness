# Governance

## Maintainers

- @ralf003 (lead maintainer)

Maintainers review PRs, cut releases, and own the security process.

## Decision making

- Lazy consensus for routine changes.
- Rule changes require: fixture, regression test, false-positive note, and
  benchmark delta when applicable.
- Schema-breaking changes require an RFC in `docs/rfcs/`.
- L3 behavior changes require two maintainer approvals.
- Public release and license changes require company/legal approval.

## Release

- SemVer for packages; independent schema version.
- `CHANGELOG.md` follows Keep a Changelog.
- Release notes state schema version, breaking changes, benchmark delta, and
  known issues.

## License

Code: Apache-2.0. Documentation and synthetic examples: CC-BY-4.0.
Public release is blocked until the `tech-deai` rule provenance is resolved.
