# EXP067 — Unknown-span arm on real gold

> **Historical report, unverified.** [EXP063 approval](ADMISSION_063.md)
> does not cover this study. Separate permission and receipt verification
> remain unresolved. Do not reuse the data or promote these results.

Run 2026-12-27 under frozen `PROTOCOL_067.md`, same reported data,
splits and lexicon as EXP063 (`ADMISSION_063.md`). Aggregates only;
receipts stay in private storage. Validation calibration selected
`(unknown_span_penalty=2.0, unknown_span_per_char=0.1)` for both B1
and B2; the test run used that frozen selection.

## Validation calibration

B0 target-stratum exactness is 0.0000 (85 validation compounds with
an out-of-lexicon constituent). The grid trades target recovery
against derivation partials almost linearly: package defaults
(0.0, 0.05) recover 24.7% of the target but produce 21.6–24.5%
derivation partials; only (2.0, 0.1) and (2.0, 0.2) satisfied the
pre-registered guards (simplex partial ≤1pp, derivation partial
≤5pp over B0), with target exactness of 2.4–3.5%.

## Test results (one run, 930 compound / 507 simplex / 985 derivation)

| Arm | Exact | Target exact (n=118) | Known exact | Simplex partial | Derivation partial |
| --- | ---: | ---: | ---: | ---: | ---: |
| B0 | 0.4376 | 0.0000 | 0.5012 | 0.0000 | 0.0000 |
| B1 (selected) | 0.4538 | 0.0169 | 0.5172 | 0.0039 | 0.0569 |
| B2 (selected) | 0.4602 | 0.0424 | 0.5209 | 0.0039 | 0.0569 |
| B1-default (reported only) | 0.5269 | 0.1695 | 0.5788 | 0.0552 | 0.2447 |
| B2-default (reported only) | 0.5290 | 0.1864 | 0.5788 | 0.0552 | 0.2284 |

Paired vs B0 (bootstrap 95% CI, seed 67): B1 target gain 2/loss 0,
CI [0.0000, 0.0424]; B2 target gain 5/loss 0, CI [+0.0085,
+0.0847]. Round-trip rate 1.0000 for every arm.

## Promotion gates

**Not passed.** Gate 1 (target CI excludes zero): B1 fails, B2
passes. Gate 3 (derivation partial increase ≤5pp): both selected
arms fail on test (+5.69pp, versus ≤3.6pp on validation — the
guard calibrated on validation did not transfer). Gate 2 (simplex
≤1pp) and gate 4 (known-constituent regression) pass. The
package-default configuration recovers far more target rows
(17–19%) but fails the guards by an order of magnitude, so no
configuration in the tested family is promotable.

## Reading

The unknown-span mechanism works as designed — partial analyses
recover real boundaries — but a single global penalty cannot
separate unknown constituents from derivation hard negatives at
this lexicon's weight distribution: any penalty low enough to
recover the target also partially analyses a quarter of
derivations. A future arm would need constituent-level evidence
(e.g. known-piece frequency thresholds), not a global penalty.
EXP067 changes no package defaults; `allow_unknown_span` remains
opt-in, default off.

## Limitations

One hash partition of one resource; target support is 118 test
rows. Derivation partials are a proxy for false splits, not a
semantic judgement. Synthetic EXP065 shapes agreed on the
penalty ordering but not on levels, as pre-registered.
