# EXP008 supervised arm — aggregate results

> **Historical report, unverified.** [EXP063 approval](../compound_allomorphs/ADMISSION_063.md)
> does not cover this study. Separate permission and receipt verification
> remain unresolved. Do not reuse the data or promote these results.

Run 2026-12-27 under `AMENDMENT_008_SUPERVISED.md` on the
CoDeRooMor v.01 lemgram view. EXP007-style per-gap logistic
classifier, train-bucket gold boundaries only, threshold selected
on the validation bucket. Aggregates only; receipt in private
storage. No teacher inputs; H1 remains untested.

| Cohort / arm | Threshold | Test macro F1 | Exact-word | Simplex false-split | Derivation split |
| --- | ---: | ---: | ---: | ---: | ---: |
| recombination / supervised | 0.6 | 0.8321 | 0.7452 | 0.0414 | 0.2883 |
| recombination / shuffled control | 0.3 | 0.2028 | 0.0075 | 0.6331 | 0.8203 |
| root_disjoint / supervised | 0.3 | 0.5936 | 0.3973 | 0.0734 | 0.2974 |
| root_disjoint / shuffled control | 0.3 | 0.1539 | 0.0274 | 0.4716 | 0.6586 |

Validation macro F1 at the selected thresholds: 0.8745
(recombination), 0.6036 (root-disjoint).

## Reading

- The supervised arm beats every non-teacher baseline on both
  cohorts: recombination F1 0.8321 vs char-lexicon DP 0.6729 and
  Morfessor 0.7075; root-disjoint 0.5936 vs Morfessor 0.3318 and
  DP 0.0046. On unseen roots, surface-context features transfer
  where a train-only dictionary cannot.
- The shuffled-label control collapses to F1 0.15–0.20 with
  high false-split rates, confirming the gain comes from gold
  boundary supervision, not the feature set alone.
- This is a segmentation result only. It does not show that
  component meanings were recovered, and it does not discharge
  H1: the teacher-assisted arm is still blocked on SALDO/Sparv
  admission. No model is promoted.
