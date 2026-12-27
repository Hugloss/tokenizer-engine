# EXP008 neural supervised arm — aggregate results

> **Historical report, unverified.** [EXP063 approval](../compound_allomorphs/ADMISSION_063.md)
> does not cover this study. Separate permission and receipt verification
> remain unresolved. Do not reuse the data or promote these results.

Run 2026-12-27 under `AMENDMENT_008_NEURAL.md` on the
CoDeRooMor v.01 lemgram view. `ResidualSequenceEncoder` (width 32,
depth 3) + linear gap head, `segment_pool` (1–4 segments),
`segmentation_nll` on train-bucket gold boundaries, seeds
11/23/37, 30 epochs, two threads. Aggregates only; receipt in
private storage. No teacher inputs; H1 remains untested.

| Cohort / seed | Test macro F1 | Exact-word | Simplex false-split | Derivation split |
| --- | ---: | ---: | ---: | ---: |
| recombination / 11 | 0.7413 | 0.6774 | 0.0355 | 0.2142 |
| recombination / 23 | 0.7335 | 0.6785 | 0.0276 | 0.1970 |
| recombination / 37 | 0.7340 | 0.6806 | 0.0394 | 0.2254 |
| root_disjoint / 11 | 0.4749 | 0.4178 | 0.0183 | 0.1035 |
| root_disjoint / 23 | 0.4806 | 0.4178 | 0.0239 | 0.1035 |
| root_disjoint / 37 | 0.4566 | 0.4110 | 0.0110 | 0.1002 |

No train rows exceeded 3 gold boundaries in either cohort, so
the 1–4 segment-count API cost no coverage here.

## Reading

- The neural arm beats the dictionary and unsupervised baselines
  on both cohorts (recombination: DP 0.6729, Morfessor 0.7075;
  root-disjoint: DP 0.0046, Morfessor 0.3318) and is stable
  across seeds (F1 spread ≤0.008 recombination, ≤0.024
  root-disjoint).
- It does not beat the simpler EXP007-style per-gap logistic
  classifier (recombination 0.8321, root-disjoint 0.5936), which
  uses richer local context features (L1–L3/R1–R3 crossings)
  than a width-32 residual encoder trained for 30 epochs.
  The gap is an architecture/training-budget result, not
  evidence about the `segment_pool` mathematics, which is exact
  for the additive-gap model it defines.
- No model is promoted. The teacher-assisted comparison (H1)
  still requires SALDO/Sparv admission.
