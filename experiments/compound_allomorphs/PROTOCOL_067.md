# EXP067 — Unknown-span arm on real gold (CoDeRooMor)

> **Historical report, unverified.** [EXP063 approval](ADMISSION_063.md)
> does not cover this study. Separate permission and receipt verification
> remain unresolved. Do not reuse the data or promote these results.

**Status: protocol frozen 2026-12-27, before any EXP067 scoring.**
Deferred by EXP063 amendment A4; EXP063's error census (115 of 516
A5 test failures had an out-of-lexicon constituent) sizes the prize.
The `allow_unknown_span` mechanism already exists in the package
(default off, one unknown span, partial analyses rank behind
recognized paths). EXP067 is evidence work, not new API.

## Question

On held-out real Swedish compounds with at least one constituent
absent from the training lexicon, does admitting one unknown span
recover exact boundaries (as a `partial` analysis) over the
EXP063 default, without materially increasing partial rates on
simplex words or derivation hard negatives?

Unlike EXP063's allomorph mechanisms, the target stratum here is
observable: a compound row is in the target stratum iff at least
one gold lexeme is absent from the training lexicon.

## Data, splits, lexicon

Identical to EXP063: CoDeRooMor v.01 lemgram view
(`ADMISSION_063.md`), schema mapping (`AMENDMENT_063_SCHEMA.md`),
surface-hash splits (65/15/20), train-only count-weighted lexicon
(single-character forms excluded, package contract), frozen
penalties (`split_penalty=2.0`, `linker_penalty=0.8`,
`edit_penalty=0.5`, `whole_bonus=1.5`, `unknown_score=0.0`),
`max_parts=8`. Leakage assertions run before any scoring.
Synthetic EXP065 shapes are supporting evidence only; they do not
select configurations.

## Arms

| Arm | Flags |
| --- | --- |
| B0 | EXP063 A0 defaults, `allow_unknown_span` off |
| B1 | B0 + `allow_unknown_span` |
| B2 | EXP063 A5 (cumulative allomorphs) + `allow_unknown_span` |

B1/B2 are run at package defaults (`unknown_span_penalty=0.0`,
`unknown_span_per_char=0.05`, `unknown_min_length=3`) and, if the
validation selection differs, at the selected configuration.

## Calibration (validation only)

Grid on the validation cohort: `unknown_span_penalty ∈ {0.0, 0.5,
1.0, 2.0}` × `unknown_span_per_char ∈ {0.05, 0.1, 0.2}`, for B1
and B2 (24 configurations). Selection rule, pre-registered: among
configurations whose validation simplex partial increase over B0
is ≤1pp and derivation partial increase over B0 is ≤5pp, pick the
highest unknown-constituent exact rate; ties break toward lower
penalty, then lower per-char. If no configuration is eligible,
package defaults are used. The selected configuration is written
to a selection file; the test run reads it and cannot reselect.

## Metrics

Exact = top analysis boundaries equal gold boundaries and status
is `recognized` or `partial`. Reported per arm: exact-boundary
rate on the unknown-constituent stratum and on known-constituent
compounds, oracle top-8 rate, partial rate on simplex and
derivation cohorts, unknown rate, round-trip rate (must be
100%), `decide()` abstention rate, and paired gain/loss/tie vs B0
with word-level bootstrap 95% CI (10,000 resamples, seed 67).

## Promotion gates (all required)

1. Target-stratum exact-boundary improvement over B0 with
   bootstrap CI excluding zero (stratum support ≥30 test rows,
   else diagnostic-only).
2. Simplex partial increase over B0 ≤1pp.
3. Derivation partial increase over B0 ≤5pp (hard guard here:
   calibration is on derivation hard negatives).
4. Known-constituent compound exact does not regress by more
   than 1pp vs B0.

Passing makes the arm a candidate for a separate default-change
decision. EXP067 changes no defaults.

## Execution and receipts

Two CPU cores, local runs only. Freeze order: this protocol →
validation calibration → selection file → **one** test run.
Receipt: per-row predictions for every test arm, configurations,
selection record, lexicon size, split manifest, code commit,
auditor recomputing every aggregate from per-row predictions.
All arms and failures preserved, including negative results.
