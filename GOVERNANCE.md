# Governance

## Maintainers

- @ralf003 (lead maintainer)

Maintainers review PRs, cut releases, and own the security process.

## Process

- [Working agreements](docs/process/WORKING-AGREEMENTS.md)
- [Review checklist](docs/process/REVIEW.md)
- [Agent team](docs/process/AGENT-TEAM.md)
- [Execution plan](docs/process/PLAN.md)
- [Branch protection status](docs/process/BRANCH-PROTECTION.md)

## Decision making

- Lazy consensus for routine changes.
- Rule changes require: fixture, regression test, false-positive note, and
  benchmark delta when applicable.
- Schema-breaking changes require an RFC in `docs/rfcs/`.
- L3 behavior changes require two human approvals outside the author, including at least one maintainer and at least one external expert; the sign-off must be **S1 or stronger** (signed commit/OIDC/enterprise trail). S0 local records are intent only.
- Public release and license changes require company/legal approval.
- Governance changes while the project has one maintainer use the bootstrap in
  `WORKING-AGREEMENTS.md` §4.1: one maintainer + independent review record + 7-day
  comment period, recorded in `docs/process/signoffs/`. This expires when a second
  human maintainer is added.

## Solo-maintainer bootstrap

GitHub does not allow self-approval. Until a second human maintainer exists, regular
PRs use an independent reviewer agent + CI as the review record. High-risk changes
(schema breaking, L3, security, release, license) still require two human approvers
outside the author, including at least one external expert; the sign-off must be
S1 or stronger. S0 local records are intent only. The reviewer agent is never a
substitute for human sign-off.

Branch protection is unavailable on the current private free-plan repository; merge
discipline is enforced by `WORKING-AGREEMENTS.md` until Pro/public enables the
settings in `BRANCH-PROTECTION.md`.

## Release

- SemVer for packages; independent schema version.
- `CHANGELOG.md` follows Keep a Changelog.
- Release notes state schema version, breaking changes, benchmark delta, and
  known issues.

## License

Code: Apache-2.0. Documentation and synthetic examples: CC-BY-4.0; see `LICENSE-docs`.
The vendored `tech-deai` code is Apache-2.0 under the authorization recorded in
`NOTICE` for issue #11. Public release requires `scripts/check_licenses.py` and the
[license inventory](docs/process/LICENSE-INVENTORY.md) to pass.
