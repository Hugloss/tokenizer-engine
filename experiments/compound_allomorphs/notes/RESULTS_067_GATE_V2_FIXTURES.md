# EXP067 guard v2 — span length / suffix shape (negative)

Run 2026-12-27 with `exp067_gate_v2_fixtures.py`, EXP064
generator v2, 500 stems, seeds 1–10. DoD (from
`docs/RESEARCH_PLAN.md` W2): a signal reducing derivation
partials by ≥50% relative at ≤2pp target-exact cost. No rule
meets it.

| rule | unknown-constituent exact | derivation partial |
| --- | ---: | ---: |
| ungated | 0.673±0.018 | 0.771±0.027 |
| len<=3 | 0.093±0.031 | 0.470±0.027 |
| len<=4 | 0.203±0.047 | 0.716±0.030 |
| len<=5 | 0.330±0.093 | 0.745±0.030 |
| len<=6 | 0.414±0.110 | 0.766±0.025 |
| no_vowel_end | 0.506±0.037 | 0.606±0.028 |
| len<=5_and_no_vowel_end | 0.276±0.091 | 0.587±0.030 |
| len<=4_and_no_vowel_end | 0.185±0.048 | 0.564±0.029 |

Length rules trade target recovery for derivation control
(39% relative reduction at len<=3 costs 58pp of target exact).
Suffix-shape rules barely move either metric. The gate line
is closed: no package flag on this evidence. Unknown spans
stay opt-in, default off, penalty-only.
