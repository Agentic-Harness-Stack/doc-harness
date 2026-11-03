Reviewer: follow [docs/process/REVIEW.md](../docs/process/REVIEW.md).

## What changed

## Why

## Tests

- [ ] unit
- [ ] integration / CLI
- [ ] regression / golden
- [ ] benchmark delta or explicit no-public-case-change baseline (if rule behavior changed)

## Contract / schema

- [ ] no schema change
- [ ] schema change + RFC link

## Process

- [ ] One issue / one concern; <=400 changed lines (or `size:justified`)
- [ ] Commits have `Signed-off-by` (DCO)
- [ ] `make check-ci` passes locally
- [ ] Rule PR: fixture + expected span/severity + FP negative + benchmark delta or no-public-case-change baseline
- [ ] Review checklist completed by a reviewer other than the author
- [ ] Governance change: 7-day comment period + sign-off record

## Privacy

- [ ] no private/confidential documents or paths
