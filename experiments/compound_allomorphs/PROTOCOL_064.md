# EXP064 — Synthetic recombination stress, failure decomposition, and EXP063 power analysis

**Status: protocol written 2026-12-22 before the sweep was run.** Stacked on
the EXP063 protocol (PR #131) and the allomorph transitions (PR #130).

## Why this experiment exists

EXP063 is blocked on CoDeRooMor admission through data-index/data-acquisition.
EXP064 uses the waiting time to answer the questions that do **not** need gold
data, and to de-risk EXP063's design before its one test run:

1. **Failure decomposition.** When the lattice fails on a compound, why:
   unmodelled transition mechanism, unknown constituent, gold path present
   but scored below `unknown_score`, or gold path present but out-ranked?
   Each cause has a different fix, and EXP063's error census needs the
   instrumentation proven beforehand.
2. **Family interaction.** Do the allomorph families interfere (added
   ambiguity causing losses) or compose cleanly, and how does that change
   as the lexicon grows from 500 to 8,000 stems?
3. **False-split risk shape.** Simplex (known, novel, inflected) and
   derivation split rates per arm vs lexicon size — the guard metric in
   EXP063, measured here as a function of lexicon scale.
4. **Penalty and threshold sensitivity.** EXP063 freezes default penalties
   for its primary comparison; EXP064 maps how much that choice matters
   (edit × split penalty grid, and the `unknown_score` threshold) so a
   frozen-default result can be interpreted.
5. **Power analysis for EXP063.** Discordant-pair rates between arms give
   McNemar sample sizes for detecting 1/2/3pp exact-boundary deltas, checked
   against EXP063's 200-row feasibility floor and CoDeRooMor's size.

## What EXP064 cannot show

The generator builds compounds with the same transition families the lattice
implements. Exact-boundary **levels** are therefore circular and say nothing
about Swedish accuracy, mechanism frequencies in real Swedish, or whether
any family should be enabled by default. Only **shapes** transfer: relative
arm ordering under controlled mechanism mix, scaling with lexicon size,
failure-cause proportions, and discordance structure. Any sentence in the
results that could be read as a Swedish claim is a defect.

## Generator (generator.py)

- Pseudo-Swedish stems from syllable templates with controlled ending
  classes (a-final 22%, e-final 18%, consonant 42%, double-consonant 10%,
  s-final 8%); 25% of stems derive from an existing stem to create substring
  relations and parse ambiguity.
- A withheld pool (5% of stems) never enters the lexicon or training
  compounds; 10% of test compounds are forced to use one withheld
  constituent (unknown-constituent stratum).
- Compounds: 2/3/4 parts (72/22/6%), Zipf constituent popularity,
  nonfinal mechanism sampled from a frozen mix (direct 42%, -s- 24%,
  drop-final-vowel 10%, degemination 8% when applicable, -a→-o/-u 5%,
  drop-e+-s- 5%, linking -a- 3%, linking -e- 3%) filtered by applicability
  to the stem's ending class. Head inflection on 30% of test compounds.
- Lexicon: inventory stems plus training-compound surfaces, weights
  `1 + train occurrence count`, mirroring EXP063 D2. Training compounds
  scale with inventory (`max(4000, 2 × stems)`) so lexicon size is not
  confounded with training-set size.
- Negatives per replicate: 1,000 simplex (known whole words, novel stems,
  inflected known stems) and 500 derivations (stem + -het/-ning/-skap/…).
- Test surfaces are disjoint from training surfaces and from each other.

## Sweep (run_exp064.py)

- Lexicon sizes {500, 2,000, 8,000} stems × seeds 1–60 = 180 replicates;
  per replicate 3,000 test compounds + 1,500 negatives × 8 arms (A0–A7 as
  in PROTOCOL_063, A7 included here because synthetic inflected heads are
  mechanism controls, not evidence).
- Coverage-ceiling diagnostic per replicate: A0/A5/A7 rerun with
  `unknown_score = -100`, separating threshold loss from lattice coverage.
- Penalty sensitivity: A5 at 2,000 stems, seeds 1–10, edit penalty
  {0, 0.25, 0.5, 1.0, 1.5} × split penalty {1, 2, 3}.
- Two worker processes. Checkpointed JSONL receipt, one line per replicate;
  rerunning resumes. Per-replicate aggregates and paired gain/loss vs A0
  are recorded; per-row predictions are not (regenerable from seed).
- Harness (harness.py) is shared with EXP063: same arms, frozen penalties,
  metrics, paired bootstrap and McNemar power functions, so EXP063 inherits
  tested scoring code.

## Analysis (analyze_exp064.py)

Per lexicon size: arm means ± seed SD for exact boundary, oracle top-8,
unknown rate, simplex false-split, derivation split, abstention; paired
A5/A7-vs-A0 gain/loss; per-stratum exact rates; coverage-ceiling deltas;
penalty-grid table; McNemar required-n for 1/2/3pp deltas at the observed
discordant rates. Results written to RESULTS_064.md with the circularity
caveat restated, negative/interference findings preserved.

## Stop

If a family shows net losses (interference) at any lexicon size, or the
threshold loss dominates mechanism gains, that is reported as a design
finding for EXP063 — it does not silently change EXP063's frozen protocol;
any EXP063 change requires its amendment process before data scoring.

## Extension (added 2026-12-22, before extension results exist)

At the repository owner's request the sweep is extended beyond the original
180 replicates, queued behind them in the same receipt: seeds 61-160 at
2,000 and 8,000 stems, plus a 20,000-stem lexicon block, seeds 1-40, to
measure whether interference losses, derivation splits and threshold loss
keep growing with lexicon scale. Same generator, arms, metrics and
checkpointing; the runner takes --sizes/--seed-start/--seed-end. Interim
results from the first 124 replicates were reported before this extension
was queued; the extension's purpose is tighter seed error bars and the
larger-lexicon scaling point, not a new hypothesis.
