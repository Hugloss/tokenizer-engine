# EXP008 fresh held-out confirmation

**Status: frozen 2026-12-27. NOT RUN — gated on separate use
permission.** The CoDeRooMor approval recorded in
`../compound_allomorphs/ADMISSION_063.md` is limited to EXP063
evaluation. This confirmation needs its own permission record
and receipt check before any gold row is read for fitting or
scoring.

## Why a fresh cohort

EXP008 variant selection (supervised v1/v2, neural) used the
`EXP063-surface-v1` test cohort, so those test numbers are no
longer confirmatory. This protocol re-partitions the admitted
gold with a new salt, `EXP068-fresh-v1|`, into train
[0, 65%), validation [65%, 80%), test [80%, 100%) by surface
hash. No row in the fresh test cohort informed any earlier
variant choice.

## Arms (fixed, no selection on test)

- `supervised_v1`: EXP007-style per-gap logistic classifier,
  threshold selected on the fresh validation bucket only.
- `char_lexicon_dp`: train-only lexicon DP (as in
  `AMENDMENT_008_BASELINES.md`).
- `whole_word`: never split (control).

## Metrics and gate

Same `evaluate()` as the other EXP008 arms, on the fresh test
cohort, recombination split only. Confirmation requires
supervised_v1 macro boundary F1 above char_lexicon_dp with a
word-level bootstrap 95% CI excluding zero. One test run.

## Permission gate

The runner refuses to run without `--permission-record`
naming a file that records the separate use permission for
this confirmation (scope, approver, date). Fixture tests run
without gold and need no permission.
