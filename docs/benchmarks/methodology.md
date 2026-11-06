# Benchmark methodology (planned)

Status: design + 6-case public pilot. v0.1 has a synthetic smoke suite, not a
quality benchmark. Case design and pilot baseline: [case-design.md](case-design.md).
Measurement model: decision D5, tracked in #23.

## Data

- 30 dev cases: 10 seed + 20 new; 10 genres; 3 difficulty levels; 2k/10k/50k chars.
- 300 frozen test cases: 10 genres × 30; human-written, human-edited AI, synthetic.
- Three annotators per case: domain expert, editor, target reader; blind, randomized,
  disagreement adjudicated; report Krippendorff's alpha (target ≥0.6).
- Separate regression set: 10 synthetic source/rewrite pairs under `benchmark/diff/`
  (5 clean / 5 mutated); used only for the diff regression test, not for the
  30/300-case measurement or quality metrics.

## Measurement model

- **Unit**: document verdict plus issue-level findings; report both.
- **Matching**: same rule family and either exact quote hash or span overlap ≥50%;
  semantic adjudication for paraphrases; one ground-truth item matches at most one
  predicted finding.
- **Aggregation**: report per-genre and pooled results with n; per-genre claims
  require n≥30.
- **Uncertainty**: Wilson 95% confidence intervals for recall/precision and
  false-positive rates.
- **Leakage**: dev/test separation, no test prompts, no tuning on the frozen set;
  record dataset and rule-bundle hashes.

## Baselines

Original, generic LLM polish, human editor, Vale, textlint, generic LLM judge,
v0.1, ablation without fact ledger/genre/suppression.

## Metrics

- P0 recall / precision
- required-element recall / false-positive rate
- specificity and judgment quality (human pairwise)
- false positives per document / per 1k chars
- over-editing rate (unjustified number/claim/thesis changes)
- reader task time and correctness
- cost / latency (p50/p95)
- needs_human precision, L3 acceptance rate

## Gates

**Sprint 3 intermediate (dev):** P0 recall ≥0.85, precision ≥0.80, plan
contradictions 9/10, empty advice 8/10.

**Final (frozen test):**

- P0 recall ≥ 0.90
- P0 precision ≥ 0.85
- required-element recall ≥ 0.90
- false positives ≤ 0.15/document
- over-editing ≤ 5%
- reader task +20%
- standard mode ≤ ¥1/document, p95 ≤ 90s

Do not publish "state of the art" before these gates are met.
