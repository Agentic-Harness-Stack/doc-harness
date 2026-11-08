# Ledger 30-case expectation matrix (agent-recorded)

> Status: **agent-recorded under policy v7 (#109). Humans may override; this is not a human sign-off.**
> Sprint 1 issue #6 requires "30/30 fixtures". The glob coverage test asserts
> `>= 30`; other ledger tests also check facts, count consistency, family coverage,
> and P1/P2 hits, and 9 files have explicit expected-extraction assertions. This
> page proposes the exact 30 cases and shows current machine output; the
> **Expected** column is agent-recorded; humans may override; it is the review basis under policy v7.
>
> **Distribution note:** issue #6's original 10 NUM / 5 DATE / 5 UNIT / 5 NEG /
> 5 SRC is amended by this proposal to 6/6/6/6/6 so every family gets equal
> positive/negative coverage. This is agent-recorded under policy v7; humans may
> override; it is the working distribution for the `>= 30` assertion.

- Baseline: `origin/main` @ `73b4360` (2026-11-05).
- Generator: `build_ledger(path)` + `evaluate_ledger_rules(ledger, text=...)`.
- Fixtures: `packages/doc-harness-audit/tests/fixtures/ledger/`.
- "Intent" comes from the existing test groups (positive = the family rule
  should fire; negative = it should not). It is not a truth claim.

## Review procedure

1. Open each fixture; confirm the proposed intent (positive/negative).
2. Fill **Expected** with the facts and rule hits a correct extractor should
   produce. Use `-` for "no fact" and `no hit` for "no rule".
3. Flag any case where current behavior is wrong; those become bug issues, not
   silently accepted baseline.
4. When all 30 are confirmed, replace the `>= 30` assertion with a table-driven
   test over this matrix (separate PR referencing #6).

## Proposed 30 cases

**TBD** is no longer used. **Expected** values are agent-recorded from the
family proposals; humans may override. **decision required** marks a contested
expected value that needs a policy decision; it is not a settled gate result. **Facts now** is machine output at the
baseline SHA, not an expected verdict.

> Expected values below are agent-recorded from the family proposals; humans may override; this is not a gate result.

| Family | Fixture | Intent | Expected (agent; human may override) | Facts now | Sources now | Anchored | Current hits |
| --- | --- | --- | --- | --- | --- | --- | --- |
| NUM | `num-01.md` | positive | agent: percentage 35% (+ `%` unit); NUM hit | 2 (percentage=1, unit=1) | none | yes | DH-FACT-NUM-001 |
| NUM | `num-02.md` | positive | agent: number 1200 + `请求/秒`; NUM hit | 2 (number=1, unit=1) | none | yes | DH-FACT-NUM-001 |
| NUM | `num-03.md` | positive | agent: percentage 18% (+ `%` unit); NUM hit | 2 (percentage=1, unit=1) | none | yes | DH-FACT-NUM-001 |
| NUM | `num-neg-01.md` | negative | agent: number 120 + `ms` + url source; NUM **decision required** | 3 (number=1, source=1, unit=1) | url | yes | - |
| NUM | `num-neg-02.md` | negative | agent: date `去年`, number 0.1, unit `个百分点`, document source; NUM **decision required**; DATE **decision required** | 4 (date=1, number=1, source=1, unit=1) | document | yes | DH-FACT-DATE-001 |
| NUM | `num-neg-03.md` | negative | agent: date `去年`, percentage 18%, `%` unit; document source (`中国信通院`), attribution source fact also present; NUM **decision required**; DATE **decision required** | 4 (date=1, percentage=1, source=1, unit=1) | attribution, document | yes | DH-FACT-DATE-001 |
| DATE | `dates.md` | positive | agent: DATE (relative `近期` + absolute `2026-03-15`) | 4 (date=2, modality=2) | none | yes | DH-FACT-DATE-001 |
| DATE | `date-pos-01.md` | positive | agent: DATE (`3月15日`) | 2 (date=1, modality=1) | none | yes | DH-FACT-DATE-001 |
| DATE | `date-pos-02.md` | positive | agent: DATE (`Q3`) | 2 (date=1, modality=1) | none | yes | DH-FACT-DATE-001 |
| DATE | `date-01.md` | negative | agent: negative DATE intent; no DATE hit; NUM tolerated; decision required (NUM heading ordinal) | 2 (date=1, number=1) | none | yes | DH-FACT-NUM-001 |
| DATE | `date-02.md` | negative | agent: negative DATE intent; no DATE hit; NUM tolerated; decision required (NUM heading ordinal) | 2 (date=1, number=1) | none | yes | DH-FACT-NUM-001 |
| DATE | `date-neg-01.md` | negative | agent: negative DATE intent; no DATE hit | 2 (date=1, modality=1) | none | yes | - |
| UNIT | `unit-pos-01.md` | positive | agent: NUM + UNIT (same metric, different magnitudes) | 4 (number=2, unit=2) | none | yes | DH-FACT-NUM-001, DH-FACT-UNIT-001 |
| UNIT | `unit-pos-02.md` | positive | agent: NUM + UNIT (same metric, different magnitudes) | 4 (number=2, unit=2) | none | yes | DH-FACT-NUM-001, DH-FACT-UNIT-001 |
| UNIT | `unit-pos-03.md` | positive | agent: NUM + UNIT (same metric, different magnitudes) | 4 (number=2, unit=2) | none | yes | DH-FACT-NUM-001, DH-FACT-UNIT-001 |
| UNIT | `unit-01.md` | negative | agent: expected number + unit `毫秒`; current emits no unit fact; decision required (extraction gap vs negative intent) | 2 (number=2) | none | yes | DH-FACT-NUM-001 |
| UNIT | `unit-02.md` | negative | agent: expected number + unit `毫秒`; current emits no unit fact; decision required (extraction gap vs negative intent) | 2 (number=2) | none | yes | DH-FACT-NUM-001 |
| UNIT | `units.md` | negative | agent: no UNIT (two different metrics) | 4 (number=2, unit=2) | none | yes | DH-FACT-NUM-001 |
| NEG | `negation.md` | positive | agent: NEG (three negation cues) | 3 (negation=3) | none | yes | DH-FACT-NEG-001 |
| NEG | `neg-pos-01.md` | positive | agent: NEG (`并非不重要`) | 1 (negation=1) | none | yes | DH-FACT-NEG-001 |
| NEG | `neg-pos-02.md` | positive | agent: NEG (`不是没有问题`) | 1 (negation=1) | none | yes | DH-FACT-NEG-001 |
| NEG | `neg-01.md` | negative | agent: negative NEG intent; no NEG hit; NUM tolerated; decision required (NUM heading ordinal) | 4 (negation=1, number=2, unit=1) | none | yes | DH-FACT-NUM-001 |
| NEG | `neg-02.md` | negative | agent: negative NEG intent; no NEG hit; NUM tolerated; decision required (NUM heading ordinal) | 4 (negation=1, number=2, unit=1) | none | yes | DH-FACT-NUM-001 |
| NEG | `neg-neg-01.md` | negative | agent: negative NEG intent; no hits | 1 (negation=1) | none | yes | - |
| SRC | `source.md` | positive | agent: SRC (attribution + vague + url; document is a source binding on the percentage, not a separate fact) + NUM | 5 (percentage=1, source=3, unit=1) | attribution, document, url, vague | yes | DH-FACT-NUM-001, DH-FACT-SRC-001 |
| SRC | `src-pos-01.md` | positive | agent: SRC + NUM | 4 (percentage=1, source=2, unit=1) | attribution, document, vague | yes | DH-FACT-NUM-001, DH-FACT-SRC-001 |
| SRC | `src-pos-02.md` | positive | agent: SRC (vague) | 1 (source=1) | vague | yes | DH-FACT-SRC-001 |
| SRC | `src-01.md` | negative | agent: negative SRC intent; no SRC hit; NUM tolerated; decision required (NUM heading ordinal) | 4 (number=2, source=2) | document, none, url | yes | DH-FACT-NUM-001 |
| SRC | `src-02.md` | negative | agent: negative SRC intent; no SRC hit; NUM tolerated; decision required (NUM heading ordinal) | 4 (number=2, source=2) | document, none, url | yes | DH-FACT-NUM-001 |
| SRC | `src-neg-01.md` | negative | agent: negative SRC intent; no SRC hit; DATE tolerated; decision required (DATE cross-family) | 4 (date=1, percentage=1, source=1, unit=1) | attribution, document | yes | DH-FACT-DATE-001 |

## Nightly proposal: NUM family (2026-11-07)

> Proposal only; not a gate result. PR base: `1b06a1f`; refreshed base: `87760cc`; evidence checked at `37860a6`.
> Generator: `build_ledger(path)` + `evaluate_ledger_rules(ledger, text=...)`.
> Expected values below are derived from each fixture's text, independently of
> the "Facts now" column; the current column is shown only to locate divergences.
> All rows are proposals. **decision required** marks rows whose expected value is contested; they are recorded as proposals, not accepted; humans may override.

| Fixture | Expected from text | Current facts | Current hits | Divergence / decision |
| --- | --- | --- | --- | --- |
| `num-01.md` | percentage 35% (+ `%` unit); NUM hit | 2 (percentage=1, unit=1) | NUM | none. |
| `num-02.md` | number 1200 + `请求/秒`; NUM hit | 2 (number=1, unit=1) | NUM | none. |
| `num-03.md` | percentage 18% (+ `%` unit); NUM hit | 2 (percentage=1, unit=1) | NUM | none. |
| `num-neg-01.md` | number 120 + `ms` + url source; NUM **decision required** | 3 (number=1, source=1, unit=1) | none | Current no-hit comes from `_rule_num` skipping a number with a usable source. The text still has a unit-bearing value; whether the negative intent or the source skip is correct is recorded as decision-required; humans may override. |
| `num-neg-02.md` | date `去年`, number 0.1, unit `个百分点`, document source; NUM **decision required**; DATE **decision required** | 4 (date=1, number=1, source=1, unit=1); unit fact is `个`, not `个百分点` | DATE | The ledger `_UNIT_RE` matches `个` at offset 0 of the tail `个百分点`, so the unit fact is `个`; `unit_from_prefix("个百分点")` is a separate path and returns empty. This is a real expected-vs-current unit divergence. A baseline exists (`较去年` matches `_BASELINE_RE`), but the usable-source skip in `_rule_num` skips every sourced `number` fact; the `_has_baseline` check only affects `percentage`/`range`. Whether skipping a sourced number with a baseline is intended is recorded as decision-required; humans may override. The DATE hit is a separate extractor effect. |
| `num-neg-03.md` | date `去年`, percentage 18%, `%` unit; document source (`中国信通院`), attribution source fact also present; NUM **decision required**; DATE **decision required** | 4 (date=1, percentage=1, source=1, unit=1) | DATE | The value is bound to a `document` source with locator `中国信通院`; `_usable_source` is false for `attribution`, so the document binding (plus the `较去年` baseline) is the discriminator, not attribution alone. This is recorded as decision-required; humans may override. |

Sources/Anchored: the main table's columns apply; this proposal proposes
Expected values as recorded proposals; not accepted; humans may override;
this is not a gate result.
Rule IDs: NUM=`DH-FACT-NUM-001`, DATE=`DH-FACT-DATE-001`.

> Unit verification (2026-11-07): `build_ledger("inline.md", text="较去年提升 0.1 个百分点（来源：中国信通院报告）。")`
> emits number `0.1 个` and unit `个`; `unit_from_prefix("个百分点")` returns empty.
> The Kilo static-review claim that `百分点` wins is not reproduced; A7 reproduced the same current output (`个`). This note is evidence for the recorded divergence, not a gate result.

## Nightly proposal: UNIT family (2026-11-07)

> Proposal only; not a gate result. Evidence at `e561e70`.
> The main table's `Current hits` are already correct; this section records
> expected behavior and divergences. Expected values are recorded proposals;
> not accepted; humans may override.

| Fixture | Expected from text | Current facts | Current hits | Divergence / decision |
| --- | --- | --- | --- | --- |
| `unit-pos-01.md` | NUM + UNIT (same metric, different magnitudes) | 4 (number=2, unit=2) | `DH-FACT-NUM-001`, `DH-FACT-UNIT-001` | none; matches. |
| `unit-pos-02.md` | NUM + UNIT (same metric, different magnitudes) | 4 (number=2, unit=2) | `DH-FACT-NUM-001`, `DH-FACT-UNIT-001` | none; matches. |
| `unit-pos-03.md` | NUM + UNIT (same metric, different magnitudes) | 4 (number=2, unit=2) | `DH-FACT-NUM-001`, `DH-FACT-UNIT-001` | none; matches. |
| `unit-01.md` | number + unit `毫秒` expected from text; current emits no unit fact | 2 (number=2) | `DH-FACT-NUM-001` | decision required: unit-extraction gap vs negative intent; NUM is a different family. |
| `unit-02.md` | number + unit `毫秒` expected from text; current emits no unit fact | 2 (number=2) | `DH-FACT-NUM-001` | decision required: same gap. |
| `units.md` | no UNIT (two different metrics) | 4 (number=2, unit=2) | `DH-FACT-NUM-001` | none. |

Sources/Anchored: the main table's columns apply. Rule IDs: NUM=`DH-FACT-NUM-001`, UNIT=`DH-FACT-UNIT-001`.

## Nightly proposal: DATE family (2026-11-07)

> Proposal only; not a gate result. Evidence at `fc3f16f`.
> Current facts/hits match the main table; this section records expected behavior.
> Recorded proposals; not accepted; humans may override.

| Fixture | Expected from text | Current facts | Current hits | Divergence / decision |
| --- | --- | --- | --- | --- |
| `dates.md` | DATE (relative `近期` + absolute `2026-03-15`) | 4 (date=2, modality=2) | `DH-FACT-DATE-001` | DATE hit on `近期` only; `2026-03-15` is precise and unflagged. |
| `date-pos-01.md` | DATE (`3月15日`) | 2 (date=1, modality=1) | `DH-FACT-DATE-001` | none; matches. |
| `date-pos-02.md` | DATE (`Q3`) | 2 (date=1, modality=1) | `DH-FACT-DATE-001` | none; matches. |
| `date-01.md` | negative DATE intent; no DATE hit; NUM tolerated | 2 (date=1, number=1) | `DH-FACT-NUM-001` | decision required: NUM-001 fires on the heading ordinal `1`, not a body claim; NUM is a different family. |
| `date-02.md` | negative DATE intent; no DATE hit; NUM tolerated | 2 (date=1, number=1) | `DH-FACT-NUM-001` | decision required: NUM-001 fires on the heading ordinal `2`, not a body claim; NUM is a different family. |
| `date-neg-01.md` | negative DATE intent; no DATE hit | 2 (date=1, modality=1) | none | none; matches. |

Sources/Anchored: the main table's columns apply. Rule IDs: DATE=`DH-FACT-DATE-001`, NUM=`DH-FACT-NUM-001`.

## Nightly proposal: NEG family (2026-11-07)

> Proposal only; not a gate result. Evidence at `e8d0b48`.
> Current facts/hits match the main table; this section records expected behavior.
> Recorded proposals; not accepted; humans may override.

| Fixture | Expected from text | Current facts | Current hits | Divergence / decision |
| --- | --- | --- | --- | --- |
| `negation.md` | NEG (three negation cues) | 3 (negation=3) | `DH-FACT-NEG-001` | none; matches. |
| `neg-pos-01.md` | NEG (`并非不重要`) | 1 (negation=1) | `DH-FACT-NEG-001` | none; matches. |
| `neg-pos-02.md` | NEG (`不是没有问题`) | 1 (negation=1) | `DH-FACT-NEG-001` | none; matches. |
| `neg-01.md` | negative NEG intent; no NEG hit; NUM tolerated | 4 (negation=1, number=2, unit=1) | `DH-FACT-NUM-001` x2 | decision required: one NUM hit is the heading ordinal `1`, the other is the body `项` value. |
| `neg-02.md` | negative NEG intent; no NEG hit; NUM tolerated | 4 (negation=1, number=2, unit=1) | `DH-FACT-NUM-001` x2 | decision required: one NUM hit is the heading ordinal `2`, the other is the body `项` value. |
| `neg-neg-01.md` | negative NEG intent; no hits | 1 (negation=1) | none | none; matches. |

Sources/Anchored: the main table's columns apply. Rule IDs: NEG=`DH-FACT-NEG-001`, NUM=`DH-FACT-NUM-001`.

## Nightly proposal: SRC family (2026-11-07)

> Proposal only; not a gate result. Evidence at `8720b6b`.
> Current facts/hits match the main table. This completes agent proposals for
> all 30 rows; the main table now records them as agent values;
> humans may override.

| Fixture | Expected from text | Current facts | Current hits | Divergence / decision |
| --- | --- | --- | --- | --- |
| `source.md` | SRC (attribution + vague + url; document is a source binding on the percentage, not a separate fact) + NUM | 5 (percentage=1, source=3, unit=1) | `DH-FACT-NUM-001`, `DH-FACT-SRC-001` | none; matches. |
| `src-pos-01.md` | SRC + NUM | 4 (percentage=1, source=2, unit=1) | `DH-FACT-NUM-001`, `DH-FACT-SRC-001` | none; matches. |
| `src-pos-02.md` | SRC (vague) | 1 (source=1) | `DH-FACT-SRC-001` | none; matches. |
| `src-01.md` | negative SRC intent; no SRC hit; NUM tolerated | 4 (number=2, source=2) | `DH-FACT-NUM-001` | decision required: NUM-001 fires on the heading ordinal `来源 1`, not a body claim. |
| `src-02.md` | negative SRC intent; no SRC hit; NUM tolerated | 4 (number=2, source=2) | `DH-FACT-NUM-001` | decision required: NUM-001 fires on the heading ordinal `来源 2`, not a body claim. |
| `src-neg-01.md` | negative SRC intent; no SRC hit; DATE tolerated | 4 (date=1, percentage=1, source=1, unit=1) | `DH-FACT-DATE-001` | decision required: DATE-001 is a different family hit; interpretation unresolved (see Observations). |

Sources/Anchored: the main table's columns apply. Rule IDs: SRC=`DH-FACT-SRC-001`, NUM=`DH-FACT-NUM-001`, DATE=`DH-FACT-DATE-001`.

## Observations to review (not verdicts)

- Several "negative" fixtures still emit a **different** family's rule
  (`num-neg-02/03`, `date-01/02`, `src-neg-01` emit `DH-FACT-DATE-001` or
  `DH-FACT-NUM-001`). That is acceptable if the negative only means "this
  family must not fire"; confirm the intended interpretation.
- `unit-01/02` and `units.md` extract numbers but no unit rule fires; confirm
  whether that is the intended negative.
- `unit-01.md`/`unit-02.md` contain a unit word, but `build_ledger` still emits
  only number facts (no unit fact) at this baseline; the table records that
  behavior rather than asserting it is correct.
- All extracted facts have `quote_hash`, so `DH-FACT-SPAN-001` cannot fire from
  these file fixtures; its behavior is covered by synthetic-fact tests.

## Agent review (policy v7)

- Reviewer: QM / A6 / A7 (review-record in PR #115)
- Basis: policy v7 (#109, `008eff2`)
- Decision: Expected column agent-recorded; humans may override
- Rollback: revert PR #115
