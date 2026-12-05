# Change-harness R1 adoption

Status: shadow. Target: R1 enforce for ordinary source and test changes, with R0
docs changes, after the shadow evidence and gate wiring in this plan are
complete.

## Goal

Make doc-harness use change-harness as its change-management gate, in this order:

1. Keep the R0 docs path working.
2. Run R1 source/test changes through the signed evidence, hidden-test, quorum,
   verification-report, permit, and merge path.
3. Enable R1 auto-merge only after a positive canary, a negative canary, and the
   required-check ruleset are in place.

R2 and R3 stay closed. Root-key custody and the root ceremony are a separate
track, not a reason to weaken the gate.

## Current state (2026-12-05)

| Item | State |
|---|---|
| Consumer mode | `shadow` on doc-harness `main` (`515174c`) |
| Pinned change-harness | `80dfc6c`; latest audited `f86e86d` adds a cosign-path fix |
| Admission environment | `admission` exists, branch policy is exactly `main` |
| Admission secrets | all ten required `CHANGE_HARNESS_*` names are present |
| Root material | root-signed lightweight policy and seat registry verify locally |
| Reviewers | two configured seats, distinct principals/vendors |
| Hidden tests | `hidden_tests/` exists outside `tests/` |
| R1 doctor | PASS |
| Enforce canary | attempted, failed closed before verdict; rolled back to shadow |

The failed canary was useful: it proved the reusable workflow is fail-closed and
exposed the missing R1 wiring below. It did not authorize a merge.

## Gaps, in priority order

### P0: reusable enforce R1 evidence wiring (change-harness)

- `trusted_evidence.py` is invoked without the pinned cosign path; fixed on
  change-harness `main` (`f86e86d`), not yet consumed by doc-harness.
- `run_profile.py --tests-only` emits count-only evidence. R1 needs the
  trusted-test evidence shape: `tests` block, expected/actual IDs,
  `removed_test_ids`, `weakened_test_ids`, `skipped_ids`, and digests.
- The reusable enforce path does not invoke `check_admission_inputs.py` or pass
  `--admission-inputs`, `--seat-registry`, `--attestations`,
  `--quorum-policy`, and `--attestation-public-keys-dir`.
- The verification report is rejected for project/profile/profile-digest/phase
  mismatch. Its producer and consumer must bind the same profile and plan.

### P1: doc-harness R1 admission evidence

- Publish per-agent public keys under `keys/`; keep private keys out of the tree.
- Define how two reviewers produce signed attestations for a PR head and how the
  admission-input verdict is generated and supplied to the gate.
- Run five to ten tests-only R1 shadow PRs after the P0 wiring exists; record
  hidden-test, verification, registry, attestation, and admission verdicts.
- Resolve the `authority.yaml` R1 auto-merge policy before promotion.

### P2: promotion and operations

- Repin doc-harness to the change-harness commit that contains the P0 fixes.
- Add `change-harness/verdict` to the required ruleset checks only after a green
  enforce canary.
- Validate the positive path (R1 tests-only auto-merge), the negative paths
  (removed/weakened/skipped test, missing attestation, stale head), and the R2
  block.
- Keep the root-key custody remediation in its own reviewed track.

## Exit criteria

- R1 tests-only PR: signed verdict success, permit consumed, ledger `MERGED`,
  no manual merge.
- Test deletion, weakening, skip, missing hidden tests, missing attestation, and
  stale head: verdict failure, no merge.
- R0 docs PR: still auto-merges.
- R2/R3: blocked.
- `r1_doctor` and `check_lightweight_trust` PASS immediately before promotion.
- No repository-scoped privileged secrets.

## Rollback

If a canary fails, return to `mode: shadow`, keep the pin and artifacts, and
restore the advisory verdict caller. Do not delete evidence or lower a gate to
make a PR pass.

## Related

- `change-harness` R1 canary procedure and readiness checklist.
- `root/lightweight-policy.json` and `root/seat-registry.json` in this
  repository.
- `docs/process/CI.md` for the current required checks and merge rules.
