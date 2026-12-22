# EXP066 — Structural abstention (synthetic shapes)

Run 2026-12-22 with `eval_exp066.py`, A7 flags, `decide()` with and without
`structural_abstention`. Synthetic only; no Swedish claim.

| stems | cohort | abstain off | abstain on | safe exact (both) |
|---|---|---|---|---|
| 500 | compound | 0.000 | 0.000 | 0.873 |
| 500 | simplex | 0.000 | 0.000 | 0.747 |
| 2000 | compound | 0.000 | 0.000 | 0.826 |
| 2000 | simplex | 0.002 | 0.003 | 0.750 |
| 8000 | compound | 0.000 | 0.000 | 0.815 |
| 8000 | simplex | 0.015 | 0.018 | 0.766 |

Derivation abstention 0.000 and safe exact 0.000 throughout (derivations
are not whole lexemes, so no clash exists to detect).

Reading: the filtering hole is real (fixture-proven: a unit-weight
competing split below `unknown_score` hides the clash) but rare under
EXP064's weight distribution, where whole lexemes usually carry enough
weight for competing splits to survive filtering. Structural abstention
adds +0.1–0.3pp simplex abstention at 2,000–8,000 stems and changes no
safe outputs in these replicates. It is a correctness fix for the
abstention contract — abstention should depend on structure, not
constituent weights — not a measurable accuracy lever here. Whether it
matters on gold depends on the real weight distribution, which EXP063's
count-only lexicon will exhibit; the decide() secondary analysis there
can report both modes.
