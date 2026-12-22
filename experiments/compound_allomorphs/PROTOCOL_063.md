# EXP063 — Swedish compound allomorph transitions on real gold (CoDeRooMor)

**Status: protocol frozen 2026-12-21, before any gold data was acquired,
inspected row-by-row, or scored.** Decisions D1–D5 below were accepted by
the repository owner on 2026-12-21. No dataset rows, fits, or quality claims
exist yet. Amendments are permitted only where this protocol explicitly
provides for them (data admission record, schema-mapping amendment,
conditional head-inflection cohort); each amendment is a separate dated
file, never an edit to the frozen text.
The transition families under test were implemented as opt-in, default-off
flags in PR #130 (`muse/compound-allomorphs`, commit `751c633`) against
`main` at `cdebaf5`, with an authored minimal-pair fixture
(`tests/test_compound_allomorphs.py`) as mechanism controls only.

This protocol is deliberately narrower than the still-unrun real-Swedish
EXP008 protocol (`experiments/real_swedish/PROTOCOL_008.md`): no external
teacher, no neural learner, no BPE/Unigram, no causal language-model claim.
EXP063 asks one question about the existing dictionary lattice. It does not
discharge EXP008's hypotheses.

## Question

EXP008 (synthetic) showed linking transitions raise exact-boundary coverage
on authored forms; EXP009 showed conservative abstention trades recall for
false-split safety; EXP010 killed boundary markers; EXP012 showed a small
synthetic token-fertility gain from hybrid training. None of these measured
real Swedish compounds.

**Primary question:** on held-out real Swedish compound lemgrams whose
constituents are known from training data (surface-disjoint recombination),
does admitting Swedish stem-allomorph transitions — linking *-a-*, final
*-a/-e* drop, *-a → -o/-u* replacement, and triple-consonant degemination —
improve exact compound segmentation over the current default transitions
(direct concatenation, *-s-* linking, final-*e* deletion + *-s-*), without
materially increasing false splits of simplex words?

**Secondary questions:**

1. Which individual family carries any gain, and on which gold stratum?
2. Does the cumulative configuration beat the best single family, or do
   families interfere through added ambiguity?
3. How large is the residual error census by mechanism (unknown constituent,
   unmodelled allomorph, scoring/ranking error, gold ambiguity)?
4. What happens on a strict root-disjoint diagnostic cohort, where
   constituents themselves are unseen?

Explicitly **not** asked here: semantic correctness of components, downstream
classification, token fertility, causal bits-per-byte, or whether any family
should become a package default. A positive result makes a family a
*candidate* for a separate default-change decision.

## Data and rights gate

Primary gold candidate: **CoDeRooMor v.01** (Volodina, Ali Mohammed &
Lindström Tiedemann 2021), DOI `10.23695/0t3q-jw74`, distributed by
Språkbanken under CC-BY-4.0: 16,230 lemgrams manually analysed for roots,
derivations, compounds and 12 binding morphemes. The lemgram-view CSV is the
intended input.

Acquisition follows repository ownership rules, unchanged:

- `data-index` owns source identity, edition and rights record;
  `data-acquisition` owns retrieval, original-byte verification and receipts.
  This repository adds no downloader and commits no publisher rows.
- Before any scoring: record canonical source identity, file SHA-256,
  licence and attribution, exact headers/encoding, and row counts.
- The CSV schema is **not** assumed from the paper. A schema-mapping
  amendment (below) is written after inspecting headers and a bounded sample,
  and frozen before any arm is scored on validation or test rows.

If the source cannot be admitted under these rules, EXP063 is reported
**blocked/not run**. No synthetic substitute may be renamed as EXP063
evidence.

## Gold mapping (schema amendment, frozen before scoring)

The amendment must define, from the actual CSV fields:

- **Compound rows:** word-formation mechanism = compounding, with at least
  two annotated roots. Derivation and root-lexeme rows form the negative
  cohorts (below).
- **Gold boundaries:** codepoint positions in the exact surface, derived by
  aligning the annotated morpheme segmentation to the surface. Binding
  morphemes attach to the left piece, matching the lattice's linker
  convention (*skogs|väg*). Degeminated forms place the boundary after the
  double consonant (*ägg|ula*, lexemes *ägg/gula*), matching the
  `allow_degemination` surface convention.
- **Gold lexeme sequence:** annotated root identities in order, with the
  mapping from annotated root form to citation lexeme written down
  explicitly (e.g. whether gold records *kyrko-* or *kyrka*). Exact-lexeme
  scoring is secondary precisely because this mapping is a judgement call;
  exact boundaries are primary.
- **Unalignable rows:** segmentations that cannot be aligned to the surface
  without inventing characters are inventoried with counts and excluded from
  boundary scoring, never silently repaired or dropped from the report.
- **Duplicate surfaces** with multiple distinct gold analyses are excluded
  from primary exact scoring (the target is undefined), counted in the
  inventory, and scored leniently (match against any gold analysis) only as
  a secondary diagnostic.
- No normalization beyond a recorded NFC identity check for deduplication.
  Swedish diacritics are never stripped; surfaces are scored as-is.

## Cohorts and splits

All rows are inventoried first: counts by mechanism, part count, binding
morpheme, length, duplicate/ambiguous surfaces, unalignable rows. Exclusions
are reported with reasons; the denominator is never quietly shrunk.

**Primary cohort — surface-disjoint recombination.** Split by normalized
surface hash, `SHA256("EXP063-surface-v1|" + surface)`, into
train [0, 65%), validation [65%, 80%), test [80%, 100%). All senses/analyses
of one surface share a partition. Complete test surfaces are unseen;
constituents may recur from training. This is the tokenizer use case:
known parts, novel compound.

**Negative cohorts** (same split): simplex root lexemes (primary
false-split guard) and derivations (hard negatives, reported separately —
a derivation split into root + suffix-like piece is not automatically a
compound false positive, so no promotion gate hangs on it).

**Secondary diagnostic — strict root-disjoint.** Hash each annotated root
identity, `SHA256("EXP063-root-v1|" + root)`, same fractions; admit a
compound only if all its roots land in one bucket. The EXP008 feasibility
analysis applies: expected exclusion is 51.5% of two-root and 71.4% of
three-root compounds, and validation support will be thin. This cohort is
reported with its support and exclusion counts and is **not** a promotion
gate. It must never be renamed or merged with the recombination cohort.

**Head-inflection cohort — conditional.** CoDeRooMor lemgrams are citation
forms, so `allow_head_inflection` is untestable on the primary cohort and
stays **off in every primary arm**. It is evaluated only if an independent
source of inflected compound forms (e.g. SALDO morphology word forms of
compound lemgrams) is admitted through the same rights gate, with its own
split and amendment. Generating inflected forms with the same suffix
inventory the arm implements would be circular and is prohibited. If no
such source is admitted, the arm is reported **not run**.

## Lexicon construction (train only)

One lexicon, identical for every arm, built exclusively from training rows:

- Entries: every training lemgram surface (simplex, derivation, compound —
  a training compound may serve as a constituent of a longer test compound,
  as in *järnväg* inside *järnvägsstation*) plus every annotated root form
  occurring in training rows.
- Weights: `1 + train occurrence count` of the form as a whole lemgram or
  as an annotated constituent. No test/validation surface, root, or count
  may enter the lexicon. No external frequency list in the primary arms.
- A uniform-weight sensitivity arm (all weights 1) is run on validation
  only, to check whether conclusions depend on the weighting choice; it is
  not a test arm unless the validation result is reported alongside.

Leakage checks, asserted in code before scoring: zero test/validation
surfaces in the lexicon as whole entries beyond what training rows contain;
split partitions pairwise disjoint by surface; root-disjoint cohort pairwise
disjoint by root identity; lexicon built before any test row is read by the
scorer.

## Arms

Same lexicon, same scoring defaults (`split_penalty=2.0`,
`linker_penalty=0.8`, `edit_penalty=0.5`, `whole_bonus=1.5`,
`unknown_score=0.0`), `max_parts=8` for every arm (so >4-part compounds are
measured, not capped; the part-count stratum is reported). Only transition
flags differ. Primary output is `analyze(word, top_k=8)`; `decide()`
abstention behaviour is a secondary analysis on the same predictions.

| Arm | Flags beyond current default |
| --- | --- |
| A0 | — (current default: `allow_s`, `allow_drop_e_s`) |
| A1 | `allow_a` |
| A2 | `allow_drop_final_vowel` |
| A3 | `allow_replace_final_a` |
| A4 | `allow_degemination` |
| A5 | cumulative A1+A2+A3+A4 |
| A6 | A5 + `allow_e` (existing linking *-e-*, for completeness) |
| A7 | `allow_head_inflection` — conditional cohort only, else not run |

Context baselines on the same cohorts: no-split, and longest-prefix exact
greedy. These contextualize A0; they are not promotion candidates.

**No penalty tuning in the primary comparison.** The question is whether the
transition families help under the frozen scoring. A secondary sensitivity
grid over `edit_penalty ∈ {0, 0.25, 0.5, 1.0, 1.5}` ×
`split_penalty ∈ {1.0, 2.0, 3.0}` is run on **validation only** for A5; if
a non-default configuration is taken to test, that is a separately labelled
arm (A5-tuned) with the validation selection recorded, never a silent
replacement of A5.

## Metrics

Primary, on the recombination test cohort:

1. **Exact-boundary accuracy** on compound rows (all gold boundaries, no
   extras), A5 vs A0 paired per word.
2. **False-split rate** on simplex test rows (predicted >1 piece), A5 vs A0.

Secondary: boundary precision/recall/F1 (micro and per-word macro),
exact-lexeme-sequence accuracy, top-8 oracle exact-boundary rate (is the
gold analysis in the lattice at all — separates coverage from ranking),
unknown rate, abstention rate and selective accuracy under `decide()`,
per-stratum results (binding morpheme type, part count 2/3/4/>4, length
band, constituent-known vs constituent-unknown), derivation-cohort split
rate, strict-root cohort results with support, UTF-8 round-trip rate
(must be 100%; any failure is a defect, not a metric tradeoff), and runtime
on two CPU cores as instrumentation only.

Error census for A5 test failures, classified before looking at aggregate
deltas per family: unknown constituent / unmodelled allomorph / gold in
top-8 but not top-1 (ranking) / gold not in lattice (coverage) / ambiguous
gold. Counts reported even if the headline result is positive.

## Statistics and promotion gates

- Paired per-word comparison for every arm vs A0: gain/loss/tie counts,
  word-level paired bootstrap (10,000 resamples, seed 63) 95% CI for the
  exact-boundary difference, McNemar test as a cross-check.
- **Feasibility floor:** if the recombination test cohort has fewer than 200
  compound rows or fewer than 200 simplex rows, EXP063 is reported as
  underpowered and no family is promoted, whatever the point estimates say.
  A family whose target stratum (gold rows exhibiting that mechanism) has
  fewer than 30 test rows is diagnostic-only for that family.
- **Cumulative promotion gate:** A5 exact-boundary improvement over A0 with
  bootstrap CI excluding zero, **and** simplex false-split rate increase
  no more than 1 percentage point.
- **Per-family gate:** a single-family arm improves exact boundaries on its
  target stratum with CI excluding zero (or, if the stratum is
  diagnostic-only, shows no overall regression), and passes the same
  simplex guard. Families failing their gate stay default-off and are
  reported as negative results, not deleted.
- Passing a gate makes a family a candidate for a separate default-change
  PR with its own review. EXP063 itself changes no defaults.

## Execution and receipts

- Two CPU cores / two numerical threads, local runs only, no hosted heavy
  Actions. Deterministic: fixed split salts and bootstrap seed above.
- Freeze order: this protocol → data admission record → schema-mapping
  amendment → split/lexicon builder + leakage assertions → validation runs
  (including sensitivity grid) → **one** test run of all arms.
- Receipt: per-row predictions for every arm on validation and test
  (surface hash, not publisher text, if redistribution is restricted),
  arm configurations, lexicon size and construction counts, split manifest
  hashes, source identity and SHA-256, code commit, Python version, and an
  independent auditor that recomputes every aggregate from the per-row
  receipt and rejects corrupted metrics.
- All arms and all failures are preserved, including families that regress
  and cohorts that turn out infeasible.

## Decisions (accepted 2026-12-21)

- **D1 — Primary cohort:** surface-disjoint recombination is primary;
  strict root-disjoint is diagnostic only. The strict split's attrition
  makes it a weak gate.
- **D2 — Lexicon weights:** train occurrence counts are primary; uniform
  weights are a validation-only sensitivity check.
- **D3 — Head inflection:** deferred to the conditional inflected-form
  cohort; off in every primary arm, reported not run if no independent
  source is admitted.
- **D4 — Promotion thresholds:** 200/200 feasibility floor, 30-row stratum
  floor, 1pp simplex false-split guard, as specified above.
- **D5 — Placement:** this protocol is committed at
  `experiments/compound_allomorphs/PROTOCOL_063.md` stacked on PR #130, so
  the freeze predates data arrival in repository history.

## Stop

If data admission fails, the schema cannot support boundary alignment, or
support floors are not met, EXP063 stops at that finding and reports it.
A negative result for any family is a result. No arm, threshold, split, or
lexicon rule may be revised after test outputs are seen; revisions require
a new experiment number.
