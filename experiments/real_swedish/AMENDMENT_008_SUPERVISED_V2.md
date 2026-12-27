# EXP008 supervised arm v2 — unseen-root generalization

> **Historical report, unverified.** [EXP063 approval](../compound_allomorphs/ADMISSION_063.md)
> does not cover this study. Separate permission and receipt verification
> remain unresolved. Do not reuse the data or promote these results.

**Frozen 2026-12-27, before fitting on gold.** The v1 per-gap
logistic classifier (L1–L3/R1–L3 + crossings) drops from F1
0.8321 (recombination) to 0.5936 (root-disjoint). This amendment
freezes a small set of feature variants aimed at unseen-root
transfer, selected on the validation bucket only.

## Variants (all train-bucket only, same labels as v1)

- **V1** (reference, already run): categorical L1–L3/R1–L3,
  cross1, cross2; LogisticRegression(C=1, balanced).
- **V2**: V1 + character 3–5-gram features of the left and
  right context windows (up to 4 characters each side).
- **V3**: V2 + train-lexicon constituent evidence: for each
  gap, the length of the longest train lexicon entry ending
  exactly at the gap (left match) and starting exactly at the
  gap (right match), plus known-constituent flags. Lexicon =
  train surfaces + train root forms, len ≥ 2 (same as the DP
  baseline). No validation/test surface enters the lexicon.
- **V3-C**: V3 with C ∈ {0.5, 1, 2}.

## Selection and evaluation

One selection on the validation bucket per cohort: highest
macro boundary F1 on validation compounds (ties → simpler
variant, then C closest to 1). The selected variant is then
evaluated **once** on the test bucket with the shared
`evaluate()`. Shuffled-label control is not repeated (v1
established the learning signal). No threshold tuning: the
v1 threshold procedure (grid {0.3…0.7}, validation-selected,
cap 3 cuts) is reused unchanged.
