Reviewer: follow [docs/process/REVIEW.md](docs/process/REVIEW.md).

## What changed

## Why

## Tests

- [ ] unit
- [ ] integration / CLI
- [ ] regression / golden
- [ ] benchmark delta (if rule behavior changed)

## Contract / schema

- [ ] no schema change
- [ ] schema change + RFC link

## Process

- [ ] One issue / one concern; <=400 changed lines (or `size:justified`)
- [ ] Commits have `Signed-off-by` (DCO)
- [ ] `make check` passes locally
- [ ] Rule PR: fixture + expected span/severity + FP negative + benchmark delta
- [ ] Review checklist completed by a reviewer other than the author

## Privacy

- [ ] no private/confidential documents or paths
