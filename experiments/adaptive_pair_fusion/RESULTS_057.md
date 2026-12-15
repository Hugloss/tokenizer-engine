# EXP057 — Input-conditioned six-view pairing, mixed results

[PR #103](https://github.com/Hugloss/tokenizer-engine/pull/103); preregistered before implementation, branch opened before fit. Measured source `1d363eef8f0ef9a4405772992cc4eac69df3c6ed`. New binary pair task; not comparable as a direct accuracy delta from EXP056's multiclass tasks.

## Design

264 first-party synthetic pairs (120/48/96 train/dev/test) from 66 families (30/12/24). Each cohort uses two positives and two negatives per family; all typed normalized focus tokens and family identifiers split disjoint (125/50/99 distinct typed focus tokens); unordered full pair uniqueness. Context vocabulary shared. Words intentionally coined/stylized, synonym/related links separately authored but co-designed, some links cover held-out words. Expected compatibility is a stipulated scenario, not verified historical spelling, trademark/entity identity, official lexical gold, clinical/supplier/taxonomy data or a normative pronunciation judgement. In particular sound-alike forms can describe different things; equivalent-form answers in the fixture are hypotheses under the author's intended scenario.

Input spans caller-tokenized/typed; exact literal case preserved. Train-only word-local character BPE (96 merge budget) and root frequencies, pair-local overlaps and bounded scalar comparisons (33 features over six views); no vocabulary of held-out forms, class/cohort/family IDs or gold labels supplied to model. Semantic graph offers explicit co-designed lexical prior, not learned synonym knowledge. No full speech model, no generative tokenizer, no Unigram or SentencePiece claim.

Train 11 arms × three initializations, 120 epochs full-batch Adam, development NLL checkpoint, two cores/BLAS threads two. Guard is derived from trained gate, no extra fit; differing protected literal or mixed word/literal pair forces rejection only. Gate and additive residual control exactly match 2708 stored and active parameters; baseline fixed 2270, all-view linear 68; BPE-only same stored fixed shape but 446 active. Therefore fixed-vs-gate not parameter-matched, while residual-vs-gate is. No time comparison/model promotion.

## Results (three seeds, same tests)

Counts over seeds repeat the same held-out pairs, not independent samples. Threshold 0.5 tie reject. Balanced ordinary/macro binary accuracy equal on balanced data. All arm/seed probabilities and weights retained.

| Arm | Mean top-1 | Correct by seed (each /96) | Mean NLL | FP / FN across seeds | Active params |
|---|---:|---|---:|---:|---:|
| bpe_only | 70.83% | [68, 67, 69] | 0.554259 | 36 / 48 | 446 |
| linear | 76.04% | [71, 74, 74] | 0.592092 | 40 / 29 | 68 |
| fixed | 77.08% | [74, 73, 75] | 0.450107 | 30 / 36 | 2270 |
| gate | 76.04% | [73, 74, 72] | 0.445358 | 29 / 40 | 2708 |
| residual | 77.43% | [75, 73, 75] | 0.456266 | 34 / 31 | 2708 |
| gate_minus_bpe | 72.57% | [71, 68, 70] | 0.636245 | 38 / 41 | 2203 |
| gate_minus_compound | 78.47% | [76, 73, 77] | 0.409841 | 32 / 30 | 2203 |
| gate_minus_spelling | 74.65% | [73, 70, 72] | 0.468074 | 33 / 40 | 2215 |
| gate_minus_sound | 77.43% | [74, 72, 77] | 0.473622 | 26 / 39 | 2227 |
| gate_minus_semantic | 75.69% | [75, 71, 72] | 0.510496 | 25 / 45 | 2215 |
| gate_minus_context | 77.08% | [72, 75, 75] | 0.489892 | 33 / 33 | 2191 |
| guarded_gate | 76.04% | [73, 74, 72] | 0.444571 | 29 / 40 | reuses gate |

Gate versus fixed: 10 corrected, 13 regressed (209 both correct, 56 both wrong); adaptive weighting reduces mean NLL slightly 0.4501→0.4454, hurts accuracy 77.08%→76.04%. Capacity-matched residual control is 77.43%, NLL 0.4563. Removing compounds yielded 78.47% and lower NLL (0.4098), an exploratory observation not a test-based promotion decision. Linear matches gate accuracy with only 68 active parameters but higher NLL. No statistically established winner. Literal guard changes 0/288 test decisions (all identifiers already correct), and probabilities/NLL only; not a measured improvement in identification.

| Cohort | BPE | Linear | Fixed | Gate | Matched residual | Gate minus compound |
|---|---:|---:|---:|---:|---:|---:|
| compound | 42/48 | 48/48 | 48/48 | 48/48 | 48/48 | 46/48 |
| context | 24/48 | 24/48 | 28/48 | 28/48 | 28/48 | 31/48 |
| identifier | 48/48 | 48/48 | 48/48 | 48/48 | 48/48 | 48/48 |
| semantic | 23/48 | 35/48 | 35/48 | 34/48 | 34/48 | 33/48 |
| sound | 32/48 | 30/48 | 29/48 | 27/48 | 30/48 | 27/48 |
| spelling | 35/48 | 34/48 | 34/48 | 34/48 | 35/48 | 41/48 |

All compound split/join and literal compatibility controls correct for full models; not real compound semantic accuracy or identifier-to-entity matching. Gate's false accept count 29 versus fixed 30 is not independent safety evidence. Gate sound drops to 27/48; 6 false accepts and 15 false rejects. Gate contextual 28/48 includes 20 false accepts; no real sense-selection quality validated. Test compound features all-zero on 72/96 and semantic all-zero on 80/96; context scalars nonzero on all cases due coverage, not necessarily informative.

## Explicit held-out examples

| Authored expected alias | BPE correct /3 | Fixed /3 | Gate /3 | Residual /3 |
|---|---:|---:|---:|---:|
| Örnar / Öhrnar | 3 | 3 | 2 | 2 |
| Örnar / Oernar | 1 | 3 | 1 | 3 |
| Växthuset / Vexthuset | 3 | 0 | 2 | 1 |
| Växthuset / W3xthuset | 3 | 0 | 0 | 0 |

All full fusion and linear arms reject authored negative Växthuset/växthustaket and Växthuset/växthotell across all three seeds, unlike BPE-only. Swedish loose_sound matches Växthuset to both Vexthuset and W3xthuset (exact spelling channels do not), but fusion still fails W3xthuset. The W3xthuset probe also intentionally changes context, so this is not isolated spelling error attribution. Both skäl/själ and skäl/stjäl are wrongly accepted by fixed, gate, residual and linear across all seeds despite negative labels. Actual same name/entity is not inferable from sound alone.

All fixed/gate/residual/linear models accept all four bilade contextual pairs, including the two authored incompatible pairs. Same focus is insufficient under different senses.

## Post hoc collision diagnosis

`COLLISION_ANALYSIS_057.json` independently groups exact archived 33-dimensional vectors (all six views) and computes, per group, the largest label count. 96 unique rows collapse to 75 distinct vectors. Two mixed-label groups contain 10 rows: one eight-row group has four positives and four negatives, one two-row group one positive and one negative. Any deterministic classifier using only these features must miss at least five rows; oracle ceiling 91/96 (94.79%). This is exact for archived inputs only, not a population ceiling, not a proposed test-label rule, and not a trained model score. The current model is far below the ceiling. Exact collisions demonstrate why richer lexical context—not merely more hidden units or gating—is required. No test tuning or model changes made after observation.

Prospective next experiment: preserve directional token/semantic evidence rather than only overlap summaries; distinguish homophones from compatible variants, test compound+variant composition, add ambiguity/abstention, use independent contextual and taxonomy data with source rights. Do not select architecture using these already viewed test rows.

## Replay

From repository root, NumPy 2.3.5/Python 3.12:

```sh
cd experiments/adaptive_pair_fusion
export PYTHONPATH=../../src OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
PYTHONHASHSEED=0 taskset -c 0,1 python -m unittest -v test_model test_audit
PYTHONHASHSEED=123 taskset -c 0,1 python audit.py --replay
PYTHONHASHSEED=0 taskset -c 0,1 python benchmark.py --out /tmp/exp057
```

All original seed receipts matched byte-for-byte across hash seeds 0/123; further exact decoded refit verified. Auditor binds exact measured dependency and experiment file subset, receipt digests, feature metadata, predictions, gate normalization, paired counts, guard, and post-hoc collision bound. 9 prefit tests and 15 including archive checks passed. No full-package or optional Torch suite or hosted CI. Cross-platform BLAS bit equality not claimed.
