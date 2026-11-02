# Benchmark methodology (planned)

Status: design only. v0.1 has a synthetic smoke suite, not a quality benchmark.

## Data

- 30 dev cases: 10 seed + 20 new; 10 genres; 3 difficulty levels; 2k/10k/50k chars.
- 300 frozen test cases: 10 genres × 30; human-written, human-edited AI, synthetic.
- Three annotators per case: domain expert, editor, target reader; blind, randomized,
  disagreement adjudicated; report Krippendorff's alpha.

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

## Gates (dev-frozen)

- P0 recall ≥ 0.90
- P0 precision ≥ 0.85
- required-element recall ≥ 0.90
- false positives ≤ 0.15/document
- over-editing ≤ 5%
- reader task +20%
- standard mode ≤ ¥1/document, p95 ≤ 90s

Do not publish "state of the art" before these gates are met.
