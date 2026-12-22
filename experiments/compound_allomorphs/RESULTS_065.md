# EXP065 — Unknown-span partial analysis (synthetic shapes)

Run 2026-12-22 with `eval_exp065.py` on EXP064 generator replicates
(seeds 1–10, A7 flags plus `allow_unknown_span`). Synthetic only: levels
are generator-dependent, the tradeoff shape is the finding. No Swedish
accuracy claim, no default change.

Baseline without unknown spans (EXP064): unknown-constituent compounds are
~5–7% exact for every arm; one missing lexeme collapses the whole word to
unknown.

## 500 stems, seeds 1-10

| penalty,per_char | unknown-constituent exact | known exact | simplex partial | derivation partial |
|---|---|---|---|---|
| 0.0,0.05 | 0.672±0.018 | 0.971±0.005 | 0.004±0.001 | 0.776±0.022 |
| 0.5,0.05 | 0.569±0.029 | 0.974±0.005 | 0.002±0.001 | 0.476±0.031 |
| 1.0,0.1 | 0.399±0.031 | 0.974±0.005 | 0.000±0.001 | 0.181±0.022 |
| 2.0,0.2 | 0.140±0.035 | 0.968±0.005 | 0.000±0.000 | 0.012±0.006 |

## 2000 stems, seeds 1-10

| penalty,per_char | unknown-constituent exact | known exact | simplex partial | derivation partial |
|---|---|---|---|---|
| 0.0,0.05 | 0.365±0.026 | 0.905±0.004 | 0.002±0.001 | 0.167±0.021 |
| 0.5,0.05 | 0.284±0.020 | 0.912±0.003 | 0.002±0.001 | 0.078±0.012 |
| 1.0,0.1 | 0.180±0.018 | 0.912±0.003 | 0.001±0.001 | 0.027±0.006 |
| 2.0,0.2 | 0.074±0.019 | 0.910±0.003 | 0.000±0.000 | 0.000±0.000 |

## Reading

- One unknown span recovers a large share of unknown-constituent compounds
  (exact boundaries 0.67 / 0.37 at the default penalty vs ~0.06 without),
  and known-compound exactness is essentially untouched: partials do not
  outrank recognized analyses.
- The cost lands on derivations, not simplex words: at the default penalty
  78% (500 stems) / 17% (2,000 stems) of derivations return a partial
  analysis (stem + unknown suffix span), while simplex partial rate stays
  ≤0.4%. A derivation *is* a known stem plus an unknown remainder, so this
  is structural, not a tuning accident.
- The penalty tradeoff is steep and lexicon-scale-dependent: the same
  penalty that is safe at 2,000 stems overgenerates at 500. There is no
  obviously transferable default; calibration belongs to gold data with
  derivation hard negatives, exactly as EXP063's cohort design provides.
- Whether a partial analysis of a derivation is harmful depends on the
  consumer: boundaries are often at the stem/suffix seam, and the unknown
  piece is explicitly marked (`lexeme=None`, status `partial`), unlike a
  false recognized split. That distinction must be measured downstream,
  not assumed.
