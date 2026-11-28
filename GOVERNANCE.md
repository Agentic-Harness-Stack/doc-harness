# Governance

> **v8 supersession:** the unified approval, review-evidence, required-check and merge rules are in [docs/process/UNIFIED-AGENT-WORKFLOW.md](docs/process/UNIFIED-AGENT-WORKFLOW.md). Where this file conflicts, that file wins.

## Maintainers

- @ralf003 (lead maintainer)
- @jokemanfire (maintainer)

Maintainers own release, security, and policy decisions. Routine PRs are reviewed
by independent agents under the agent review gate; maintainers do not approve each
PR. The `maintainers` team also contains both accounts; `writers` contains
@zyw02.

## Process

- [Operating model / merge policy v7](docs/process/MERGE-GUARDIAN.md)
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
- Routine PRs require an independent agent review record and CI; **no per-PR
  human approval** is required.
- R2 changes (contracts, schema, `.github/`, process, release/license/security,
  L3, breaking changes) require an independent review with A6/A7 evidence and an owner policy
  sign-off in `docs/process/signoffs/`. L3 execution requires the owner-approved
  policy sign-off and the external evidence recorded in the L3 plan; there is no
  per-PR human approval.
- Public release and license changes require the policy sign-off and legal/
  company approval recorded in the release checklist.
- Policy changes are R2: owner instruction + sign-off record. A policy change
  without a sign-off record is invalid.

## Protection and autonomy

`main` is protected by the active `main-protection` ruleset: PR, strict required
checks, linear history, no force-push/deletion, no bypass. The repository uses
**rebase merges only**; see [branch protection](docs/process/BRANCH-PROTECTION.md).
The owner retains `hold`/veto and incident authority, but this is not a per-PR
approval gate.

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
