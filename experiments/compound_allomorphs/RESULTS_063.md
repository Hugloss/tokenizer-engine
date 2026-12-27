# EXP063 — Swedish compound allomorph transitions on real gold

Run 2026-12-27, one test run after validation-only checks, under the
frozen `PROTOCOL_063.md`, accepted amendment A1–A3
(`AMENDMENT_063_2026-12-22.md`) and schema amendment
(`AMENDMENT_063_SCHEMA.md`). Data: CoDeRooMor v.01 lemgram view,
described in [the scope summary](ADMISSION_063.md). The run notes
report a successful receipt check. The auditor shares scoring helpers
with the runner. Private receipts were unavailable for independent
verification during integration.

## Cohorts

Surface-disjoint recombination (salt `EXP063-surface-v1`):
8,746 train / 1,810 validation / 2,422 test eligible rows
(13,815 converted of 16,230; 325 unalignable, 507 duplicate rows,
5 ambiguous surfaces inventoried). Test: 930 compound, 507 simplex,
985 derivation. Floors met (≥200/200); framing
`promotion_gating` (930 ≥ 550 compound test rows; minimum
detectable delta 2.25pp at the EXP064 discordant shape).
Lexicon: 10,047 training forms (count-weighted; single-character
forms excluded per package contract).

## Validation (pre-test, no test rows scored)

| Arm | Exact | Oracle top-8 | Simplex false-split |
| --- | ---: | ---: | ---: |
| A0 | 0.4836 | 0.5451 | 0.0728 |
| A5 | 0.4795 | 0.5546 | 0.0728 |
| A6 | 0.4863 | 0.5656 | 0.0728 |

Uniform-weight sensitivity (all weights 1): A0 and A5 exactness
collapse to 0.0000 — conclusions depend entirely on train-count
weighting. A5 penalty grid (15 configurations): best 0.4809 vs
default 0.4795 — flat, no tuning taken to test; frozen defaults
were used for the test run.

## Test results (one run)

| Arm | Exact | Oracle top-8 | Simplex false-split | Derivation split | Unknown |
| --- | ---: | ---: | ---: | ---: | ---: |
| A0 | 0.4376 | 0.5161 | 0.0868 | 0.3736 | 0.3065 |
| A1 (`allow_a`) | 0.4355 | 0.5183 | 0.0868 | 0.3878 | 0.2978 |
| A2 (`allow_drop_final_vowel`) | 0.4409 | 0.5237 | 0.0888 | 0.3787 | 0.2989 |
| A3 (`allow_replace_final_a`) | 0.4441 | 0.5247 | 0.0868 | 0.3736 | 0.3011 |
| A4 (`allow_degemination`) | 0.4376 | 0.5161 | 0.0868 | 0.3756 | 0.3054 |
| A5 (cumulative) | 0.4452 | 0.5344 | 0.0888 | 0.3949 | 0.2839 |
| A6 (A5 + `allow_e`) | 0.4581 | 0.5462 | 0.0907 | 0.4020 | 0.2731 |

Paired vs A0 (gain/loss/tie; bootstrap 95% CI, seed 63):

| Arm | Gain | Loss | CI | Mean |
| --- | ---: | ---: | --- | ---: |
| A1 | 2 | 4 | [-0.0075, 0.0032] | -0.0022 |
| A2 | 3 | 0 | [0.0000, 0.0075] | +0.0032 |
| A3 | 6 | 0 | [+0.0022, +0.0118] | +0.0065 |
| A4 | 0 | 0 | [0.0000, 0.0000] | 0.0000 |
| A5 | 11 | 4 | [0.0000, +0.0161] | +0.0075 |
| A6 | 23 | 4 | [+0.0097, +0.0323] | +0.0204 |

Round-trip rate 1.0000 for every arm. Derivation guard (A3): no
alerts (largest increase +2.84pp for A6, below the 5pp threshold).
Diagnostic A5-nothreshold exact 0.4462; threshold census recovers
only 1 top-1 — the `unknown_score` threshold is not the bottleneck.

## Promotion gates

- **A5 cumulative gate: NOT passed.** Simplex false-split increase
  is +0.20pp (within the 1pp guard), but the bootstrap CI includes
  zero ([0.0000, +0.0161]). No family is promoted by EXP063.
- **Per-family gates:** A1 is diagnostic-only (`a_link` support is
  4 test rows); A2/A3/A4 target strata are unobservable in the gold
  annotation (schema amendment), so their per-family gates cannot
  be applied as written. A3 shows a CI-excluding-zero overall gain
  (+0.65pp, simplex unchanged) and is a *candidate* for a separate
  default-change decision — not a protocol promotion. A4 changes
  nothing (no observable degemination cases; the degemination
  surface shape occurs ~19 times in the whole file).
- **A6** (+2.04pp, CI excludes zero) is cumulative-plus-existing
  flag, not a single-family gate; also a candidate only.

## Error census (A5, 516 compound failures)

Unknown constituent 115, ranking (gold in top 8, not top 1) 81,
coverage (gold not in top 8, all lexemes known) 320. The dominant
residual is coverage, not ranking or thresholding — consistent
with the schema amendment's finding that gold root forms are
stems whose citation forms the lexicon may not contain.

## Root-bucket diagnostic (not a gate)

Only the test rows were filtered. The lexicon still uses the original
training split, so this diagnostic cannot demonstrate root disjointness.

468 compounds excluded (roots split across buckets); test support
37 rows: A0 0.5405, A5 0.5946. Below any support floor; reported
for shape only.

## Limitations

First real-gold measurement of these transitions, but: gold root
forms are stems, so exact-lexeme accuracy (0.31–0.33) and mechanism
strata are limited as documented; the test cohort is one hash
partition of one resource; no semantic, downstream, fertility or
causal claim is made. EXP063 changes no package defaults. A7
(head inflection) was not run — no independent inflected-form
source was admitted, as the protocol pre-registered.
