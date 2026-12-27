# EXP008 baseline-only amendment — non-teacher comparators

> **Historical report, unverified.** [EXP063 approval](../compound_allomorphs/ADMISSION_063.md)
> does not cover this study. Separate permission and receipt verification
> remain unresolved. Do not reuse the data or promote these results.

**Frozen 2026-12-27, before any baseline is fitted on gold.** The
teacher (SALDO/Sparv) is still unadmitted, so H1 (teacher vs no-teacher) is not
identifiable. This amendment freezes the non-teacher comparators
from `PROTOCOL_008.md` so their results are comparable when the
teacher arrives. It does not change H1/H2/H3 or the promotion gate.

## Scope

- Gold: CoDeRooMor v.01 lemgram view (`ADMISSION_063.md`,
  schema `AMENDMENT_063_SCHEMA.md`), converted by
  `experiments/compound_allomorphs/gold_converter.py`.
- Cohorts: (1) surface-disjoint recombination (salt
  `EXP063-surface-v1`, 65/15/20); (2) strict root-disjoint using
  `preflight.family_bucket` (salt `EXP008-root-partition-v1`) on
  annotated root forms — a word is admitted to a bucket only if
  all its roots hash to that bucket. Train on the train bucket
  only, in each cohort separately.
- Comparators, all train-only: `whole_word` (never split);
  `char_lexicon_dp` (train surfaces + root forms, len ≥ 2,
  additive DP over `log1p(freq)` with split/linker penalties,
  linker variants `+s/+e/+o/+a`); `sentencepiece_bpe` and
  `sentencepiece_unigram` at vocabularies 400/800/1600, trained
  on unique train surfaces; `morfessor_baseline` (Morfessor 2.0,
  defaults, one batch pass over train surfaces with frequencies).
  The neural supervised arm (1–4 segment counts) and all teacher
  arms are **not run** here.
- Metrics: macro boundary F1 (per-word F1 averaged over compound
  rows), exact-word segmentation accuracy on compounds, simplex
  false-split rate, derivation split rate, and the share of
  compound rows with >4 gold parts (coverage limitation, not a
  failure). Report both cohorts; no tuning on test.

## Freeze order

This amendment → implementation + fixture tests → one run on
gold → aggregate-only results. Receipts stay in private
storage; this repository records aggregates only.
