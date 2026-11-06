# Benchmark case design (30-case suite)

Status: design + 6-case public pilot. This is **not** a quality claim and not a
state-of-the-art result. Engine under test: Doc-Harness v0.1.0 (`1eadea3`).

Related: [methodology](methodology.md) · [benchmark README](../../benchmark/README.md).

## 1. Scope

The 30-case suite is a **dev/design suite** for case quality, matching rules and
harness plumbing. It is not the frozen evaluation set. The final claim-bearing
set remains the 300-case frozen test set described in
[methodology](methodology.md), with three blind annotators and adjudication.

The 6 public pilots in this change are reduced-length slices (roughly 0.5k-0.9k
chars), not the 2k/10k/50k final tiers. They prove that the manifest, runner,
matching and reporting path work end to end. They do not measure length effects,
per-genre quality or generalization.

The repository also contains `benchmark/diff/`, a separate regression suite for
source-vs-rewrite protected-fact drift: 10 synthetic pairs, 5 clean and 5 mutated
(percentage, date, unit, negation, roadmap dependency marker), with a manifest
and the `tests/test_diff_pairs.py` test. It is **not** part of the 30-case suite
or the 300-case frozen set, and it produces no quality, precision, or recall
metric; the clean pairs assert zero hard drift and the mutated pairs assert the
listed hard-drift finding. Details:
[benchmark/diff/README.md](../../benchmark/diff/README.md).

## 2. 30-case matrix

Ten genres × three variants. Every genre contributes one S, one M and one L
case, so difficulty and length are balanced by construction.

| Genre | S (2k, easy) | M (10k, medium) | L (50k, hard) |
|---|---|---|---|
| proposal | 1 | 1 | 1 |
| architecture | 1 | 1 | 1 |
| report | 1 | 1 | 1 |
| whitepaper | 1 | 1 | 1 |
| weekly | 1 | 1 | 1 |
| minutes | 1 | 1 | 1 |
| prd | 1 | 1 | 1 |
| standard | 1 | 1 | 1 |
| academic | 1 | 1 | 1 |
| summary | 1 | 1 | 1 |
| **Total** | **10** | **10** | **10** |

Counts:

- 30 cases = 10 genres × 3 variants.
- Difficulty: 10 easy / 10 medium / 10 hard.
- Length: 10 × 2k / 10 × 10k / 10 × 50k chars, measured after parsing.
- 6 clean controls (20%): zero known P0/P1 findings; must stay clean through
  matching. Clean controls are disjoint from adversarial cases.
- 3 adversarial cases (10%): deliberately injected P0 traps such as a gated
  roadmap missing owner/dependency/criteria, contradictory numbers, or a
  document that looks complete but has no decision.
- 21 standard cases: the remaining slots, with 1-3 known findings each.

Controls are distributed across genres and lengths rather than clustered in one
genre. Adversarial cases are tagged and never counted as clean controls.

### Splits

- `public`: publishable synthetic cases; may ship with the repository.
- `dev`: local development cases used for rule tuning; not published.
- `test`: frozen evaluation cases; never used for tuning or prompt iteration.

The 30-case suite lives in `dev`/`test` according to the leakage policy below.
The 6 pilots are `public` because they contain only synthetic text.

## 3. Case card

Every case, public or private, carries the same card fields in the manifest.

| Field | Required | Meaning |
|---|---|---|
| `doc_id` | yes | Stable ID, `PUB-*`, `DEV-*` or `TEST-*`. |
| `path` | yes | Repository-relative path. Absolute paths are rejected. |
| `split` | yes | `public`, `dev` or `test`. |
| `case_type` | yes | `standard`, `clean_control` or `adversarial`. |
| `genre` | yes | One of the ten genres above. |
| `length_class` | yes | `2k`, `10k` or `50k`; pilots use `pilot_short`. |
| `length_chars` | yes | Parsed character count, recorded when frozen. |
| `audience` | yes | Intended readers, e.g. 技术负责人, 架构评审. |
| `purpose` | yes | `decide`, `inform`, `review`, `record`, etc. |
| `provenance` | yes | Source, author/role, created date, notes. |
| `license` | yes | SPDX identifier; public docs use `CC-BY-4.0`. |
| `known_findings` | yes | Ground-truth list; empty for a clean control. |
| `focus` | no | Dimensions this case is designed to exercise. |
| `notes` | no | Known ambiguity or annotation caveats. |

Each `known_findings` item has:

| Field | Required | Meaning |
|---|---|---|
| `id` | yes | Ground-truth ID, unique within the suite. |
| `dimension` | yes | `argument`, `genre`, `fact_fidelity`, `ai_tells`, etc. |
| `severity` | yes | `P0`, `P1`, `P2` or `info`. |
| `layer` | no | `D`, `L4`, `L3`, `L2`, `L1`, `L0`. |
| `title` | yes | Short human-readable defect statement. |
| `span` | no | `{start, end}` offsets and/or section/quote anchor. Null means absence. |
| `quote_hash` | no | Stable hash of the exact quoted evidence. |
| `rule_family` | no | Expected family, e.g. `argument.roadmap`. |
| `expected_action` | yes | What a correct finding or L3 action should do. |
| `requires_llm` | no | True if v0.1 is expected to defer this finding. |

`span` and `quote_hash` are optional for absence findings (for example a missing
risk section). When both are absent, matching falls back to rule family and
severity and the case is marked as lower-confidence ground truth.

## 4. Matching rule

A prediction matches a ground-truth item only when all of the following hold:

1. **Rule family** is the same. Families are `argument.roadmap`,
   `genre.required_element`, `ai_tells.lexical`, and the ledger families
   `fact_fidelity.num`, `fact_fidelity.date`, `fact_fidelity.unit`,
   `fact_fidelity.neg`, `fact_fidelity.src`, `fact_fidelity.span`.
2. **Severity is within ±1 level** (`P0/P1/P2` order, `info` below `P2`).
3. **Anchor matches** by at least one of:
   - exact `quote_hash`, or
   - span overlap ≥ 50%, defined as
     `intersection / ground_truth_span_length ≥ 0.5`, or
   - for section-level findings without offsets, the same section anchor.

Additional constraints:

- One ground-truth item matches at most one predicted finding.
- One predicted finding satisfies at most one ground-truth item; assignment is
  deterministic and greedy by highest overlap, then severity, then rule ID.
- Paraphrases are not auto-matched. They go to human semantic adjudication in
  the frozen test set and are excluded from automatic precision/recall.
- Severity tolerance is reported separately: exact-severity match and ±1 match.
- Missing-element findings (`span` absent) match by family and severity only.

The pilot runner implements this subset: `quote_hash` if present, span overlap
if integer offsets are present, `rule_family` + optional `rule_id`, severity ±1,
then dimension fallback. The pilots currently exercise the family/severity path,
not quote-hash or offset overlap.

## 5. Pre-registered metrics

These metrics are fixed before any frozen run. We do not add, remove or reweight
them after seeing results.

**Primary (claim-bearing):**

- P0 recall.
- P0 precision.

**Secondary:**

- Required-element recall and false-positive rate.
- False positives per document and per 1k chars.
- Over-editing rate: unjustified number/claim/thesis changes.
- `needs_human` precision.
- L3 acceptance rate after human sign-off.

**Exploratory (not claim-bearing):**

- Specificity and judgment quality via human pairwise comparison.
- Reader task time and correctness.
- Cost per document and p50/p95 latency.
- Per-genre breakdowns, only with n ≥ 30.

**Uncertainty and aggregation:**

- Wilson 95% confidence intervals for recall, precision and false-positive rates.
- Pooled and per-genre results, always reported with n.
- Pilot results (n = 6) are descriptive only; no confidence interval is treated
  as a quality claim.

**Leakage controls:**

- `dev`/`test` separation; no test prompts or test text in tuning.
- Record dataset hash, rule-bundle hash and engine commit for every run.
- No metric-based selection on the frozen set.

The numeric gates remain those in [methodology](methodology.md), not this pilot.

## 6. Baselines

| Baseline | Pilot status | Notes |
|---|---|---|
| Original document | not run | No-edit reference; known findings are the ground truth. |
| Generic LLM polish | not run | Planned v0.2; same prompt across genres. |
| Human editor | not run | Planned v0.2; two editors, adjudicated. |
| Vale | not run | Chinese coverage is partial; report per applicable rule. |
| textlint | not run | Chinese preset; same corpus and matching rule. |
| Generic LLM judge | not run | Planned v0.2; blind to rule families. |
| Doc-Harness v0.1 deterministic | **run** | This table. Deterministic scan + genre elements. |
| Ablation: no ledger / genre / suppression | not run | Planned after ledger is wired into the runner. |

The pilot baseline is only the v0.1 deterministic engine. It is not a comparison
against human editors, LLM baselines or ablated variants.

### v0.1 pilot baseline (6 public pilots)

Command: `uv run python benchmark/run.py` on `1eadea3`, Doc-Harness 0.1.0.

| doc_id | genre | verdict | issues | L3 | expected/found |
|---|---|---|---:|---:|---:|
| PUB-002 | proposal | warn | 9 | 0 | 2/2 |
| PUB-003 | architecture | fail | 3 | 1 | 3/3 |
| PUB-004 | report | warn | 4 | 0 | 2/2 |
| PUB-005 | whitepaper | warn | 2 | 0 | 2/2 |
| PUB-006 | weekly | pass | 2 | 0 | 0/0 |
| PUB-007 | minutes | fail | 6 | 0 | 2/2 |

Totals: 6/6 cases completed, 11/11 expected findings matched, 26 issues, 1 L3
proposal. The clean control (PUB-006) emitted two P2 style diagnostics but no
P0/P1 finding. The existing smoke case PUB-001 still runs (7/7 total including
the smoke case) and is not part of the pilot denominator.

What this table does **not** show:

- It does not show recall or precision on unseen documents.
- It does not show that clean documents stay clean in general.
- It does not show that findings are semantically correct; ground truth is
  author-written for the pilot.
- It does not show length, genre or adversarial robustness beyond these six
  short slices.

## 7. Public, private, license and provenance

**Public cases** (`benchmark/public/`):

- Synthetic text only. No customer documents, internal URLs, real metrics,
  personal names, tickets or absolute paths.
- License: `CC-BY-4.0` for case text and docs; code remains Apache-2.0.
- Provenance records `source: synthetic`, author/role, creation date and notes.
- The privacy check (`scripts/check_privacy.py`) must pass before commit.
- The manifest validator rejects absolute paths, `..` traversal and
  `benchmark/private/` references in the public manifest.

**Private cases** (`benchmark/private/`):

- `manifest.local.json` is local-only and gitignored.
- Private cases never appear in public manifests, reports or PRs.
- Only redacted aggregates may be published, and only after review.

**Provenance rules:**

- Every case names its source: `synthetic`, `human`, `ai_draft_human_edited`, or
  `licensed_third_party`.
- Licensed third-party text must carry the original license and attribution.
- AI-drafted text must record the model family and the human edit step.
- Numbers in synthetic cases are illustrative and marked as such.

**License rule for the pilot:**

- Case text: CC-BY-4.0.
- Runner, manifest and scripts: Apache-2.0.
- No third-party case text is included in this change.

## 8. Harness interface

```bash
# All public cases (smoke + 6 pilots)
uv run python benchmark/run.py

# One split, machine-readable output
uv run python benchmark/run.py --split public --format jsonl
uv run python benchmark/run.py --split public --format csv

# Local private seed
DAE_WORKSPACE=/path/to/workspace uv run python benchmark/run.py --private
```

`--format` emits normalized rows with
`doc_id, split, genre, verdict, issues, l3, expected, found, deferred, chars`.
The runner validates required manifest fields before auditing and refuses
absolute paths or public references to private cases.

## 9. Non-claims and limitations

- This is a **pilot**, not a benchmark result. Do not cite it as evidence that
  Doc-Harness is accurate, better than baselines, or production-ready.
- n = 6, all synthetic, all short, all written by the maintainers. Selection and
  ground truth are not independent.
- v0.1 is deterministic and does not run claim-evidence, steelman, reader-task
  or LLM judges. Many real defects are out of scope.
- The known findings are author-defined, not independently annotated. There is
  no inter-annotator agreement for this pilot.
- Matching in the pilot uses dimension/rule-family and severity; quote-hash and
  span-overlap paths are implemented but not yet exercised by these cases.
- Clean-control pass means "no P0/P1 finding in this short synthetic text", not
  a precision guarantee.
- Per-genre and per-length claims remain forbidden until the 30-case suite and
  the 300-case frozen test set meet the gates in
  [methodology](methodology.md).
