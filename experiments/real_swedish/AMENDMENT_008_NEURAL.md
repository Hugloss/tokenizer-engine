# EXP008 neural supervised arm — `segment_pool` boundary learner

> **Historical report, unverified.** [EXP063 approval](../compound_allomorphs/ADMISSION_063.md)
> does not cover this study. Separate permission and receipt verification
> remain unresolved. Do not reuse the data or promote these results.

**Frozen 2026-12-27, before fitting on gold.** Implements the
probabilistic segmentation comparator from `PROTOCOL_008.md`
without the teacher. No teacher bytes, no validation/test labels
in training.

## Design

- Items are Unicode codepoints (not bytes), so gold codepoint
  boundaries map directly onto `segment_pool` gap positions.
  Vocabulary: distinct codepoints in the train bucket, id 0
  reserved for padding.
- Model: `ResidualSequenceEncoder` (width 32, depth 3) + linear
  gap head; `segment_pool` with `allowed_counts=(1, 2, 3, 4)`
  (the package API limit); trained with `segmentation_nll`
  against train-bucket gold boundary sets.
- Training: Adam (lr 0.01), batch 64, 30 epochs, two threads,
  seeds 11/23/37 (protocol). Rows with more than 3 gold
  boundaries (>4 segments) are excluded from training and
  reported as coverage loss; predictions are capped at 3 cuts
  by the allowed-count constraint.
- Evaluation: MAP decode on test buckets, same `evaluate()` as
  the other EXP008 arms, per cohort. No threshold or epoch
  selection on test; the final epoch is evaluated.
