# EXP067 constituent-evidence gate — authored fixtures (negative)

Run 2026-12-27 with `exp067_gate_fixtures.py`, EXP064 generator
v2, 500 stems, seeds 1–10, A7 + `allow_unknown_span` at package
defaults. The gate accepts a partial analysis only when at least
one known piece has lexicon weight ≥ gate. Synthetic only; no
Swedish or gold claim.

| gate | unknown-constituent exact | known exact | simplex partial | derivation partial |
| --- | ---: | ---: | ---: | ---: |
| 1.0 (ungated) | 0.673±0.018 | 0.976±0.005 | 0.005±0.001 | 0.771±0.027 |
| 2.0 | 0.673±0.018 | 0.976±0.005 | 0.005±0.001 | 0.771±0.027 |
| 3.0 | 0.673±0.018 | 0.976±0.005 | 0.005±0.001 | 0.771±0.027 |
| 5.0 | 0.673±0.018 | 0.976±0.005 | 0.005±0.001 | 0.771±0.027 |
| 10.0 | 0.666±0.018 | 0.976±0.005 | 0.005±0.001 | 0.714±0.025 |
| inf (reject all) | 0.068±0.032 | 0.966±0.004 | 0.000±0.000 | 0.000±0.000 |

Reading: known-piece frequency does not separate unknown
constituents from derivation hard negatives in these shapes —
both have frequent known pieces. The gate moves only when it
rejects nearly everything. Do not add a package flag on this
evidence; a future gate would need evidence beyond known-piece
frequency (e.g. span-length or suffix-shape signals), validated
on fixtures first.
