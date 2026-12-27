# EXP008 supervised arm — training-only human boundary supervision

> **Historical report, unverified.** [EXP063 approval](../compound_allomorphs/ADMISSION_063.md)
> does not cover this study. Separate permission and receipt verification
> remain unresolved. Do not reuse the data or promote these results.

**Frozen 2026-12-27, before fitting on gold.** Implements the
`tokenizer_engine_supervised` comparator from `PROTOCOL_008.md`
without the teacher. No teacher bytes, no validation/test labels
in training.

## Design

- Model: EXP007-style per-gap logistic classifier
  (`DictVectorizer` + `LogisticRegression(C=1, class_weight=
  'balanced')` over left/right context features L1–L3, R1–R3,
  cross1, cross2 — surface only, no gold inputs to features).
- Training: gold boundaries of the train bucket only, separately
  per cohort (recombination surface split; strict root-disjoint
  root-hash split, as in `AMENDMENT_008_BASELINES.md`).
- Prediction: gaps with probability ≥ threshold, capped at the
  top 3 gaps (1–4 segment-count API constraint); threshold
  selected on the **validation bucket** over {0.3, 0.4, 0.5,
  0.6, 0.7} by macro boundary F1 on validation compounds
  (ties → threshold closest to 0.5). One test evaluation per
  cohort at the selected threshold.
- Negative control: identical pipeline with training labels
  permuted (seed 11), evaluated on test at the same threshold
  selection procedure (its own validation selection).
- Metrics: same `evaluate()` as the baselines amendment.
  Gold rows with >4 parts (≥4 boundaries) are reported as a
  coverage limitation, not silently dropped from the
  denominator.
