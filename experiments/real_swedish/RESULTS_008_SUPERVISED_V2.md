# EXP008 supervised v2 — negative result

> **Historical report, unverified.** [EXP063 approval](../compound_allomorphs/ADMISSION_063.md)
> does not cover this study. Separate permission and receipt verification
> remain unresolved. Do not reuse the data or promote these results.

Run 2026-12-27 under `AMENDMENT_008_SUPERVISED_V2.md`. Variant
selected on the validation bucket, one test evaluation. The
v2 feature enrichments did **not** close the unseen-root gap.

| Cohort | Variant | Validation F1 | Test F1 | Test exact |
| --- | --- | ---: | ---: | ---: |
| recombination | V2 (n-grams) | 0.8367 | 0.8153 | 0.7054 |
| recombination | V3 (V2 + lexicon) | 0.6314 | — | — |
| recombination | V3 C=0.5 / C=2 | 0.6291 / 0.6271 | — | — |
| root_disjoint | V2 (n-grams) | 0.4984 | 0.5628 | 0.4863 |
| root_disjoint | V3 (V2 + lexicon) | 0.4078 | — | — |
| root_disjoint | V3 C=0.5 / C=2 | 0.4353 / 0.4013 | — | — |

Reference (v1, `RESULTS_008_SUPERVISED.md`): recombination
validation 0.8745 / test 0.8321; root-disjoint validation
0.6036 / test 0.5936.

## Reading

- Character 3–5-gram context features (V2) lose to the simple
  L1–L3/R1–L3 crossing features on both validation and test.
- Train-lexicon constituent evidence (V3) hurts badly: it
  teaches the classifier to trust dictionary matches that do
  not transfer to unseen roots — exactly the failure mode the
  root-disjoint cohort exists to expose.
- The unseen-root gap (test F1 0.59 vs 0.83) is therefore not
  a feature-richness problem at this scale. Closing it needs
  different evidence (teacher supervision, distributional
  context), not more local features. v1 remains the best
  non-teacher supervised arm. No model is promoted.
