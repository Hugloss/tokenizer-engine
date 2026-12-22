# EXP065 v2 • recognized paths first, generator v1
## 500 stems, seeds 1-10
| penalty,per_char | unknown-constituent exact | known exact | simplex partial | derivation partial |
|---|---|---|---|---|
| 0.0,0.05 | 0.673±0.018 | 0.976±0.005 | 0.004±0.001 | 0.776±0.022 |
| 0.5,0.05 | 0.570±0.030 | 0.975±0.005 | 0.002±0.001 | 0.476±0.031 |
| 1.0,0.1 | 0.399±0.031 | 0.974±0.005 | 0.000±0.001 | 0.181±0.022 |
| 2.0,0.2 | 0.140±0.035 | 0.968±0.005 | 0.000±0.000 | 0.012±0.006 |
## 2000 stems, seeds 1-10
| penalty,per_char | unknown-constituent exact | known exact | simplex partial | derivation partial |
|---|---|---|---|---|
| 0.0,0.05 | 0.366±0.026 | 0.917±0.003 | 0.002±0.001 | 0.166±0.022 |
| 0.5,0.05 | 0.284±0.020 | 0.916±0.003 | 0.002±0.001 | 0.078±0.012 |
| 1.0,0.1 | 0.180±0.018 | 0.913±0.003 | 0.001±0.001 | 0.027±0.006 |
| 2.0,0.2 | 0.074±0.019 | 0.910±0.003 | 0.000±0.000 | 0.000±0.000 |

## Replay and interpretation

Run on clean commit `f6b7baf145e5824bb51337236606c3c043cfed88` with
CPython 3.12.16 and two numerical threads using
`taskset -c 0,2 python -B experiments/compound_allomorphs/eval_exp065.py`.
An initial run on sibling logical CPUs 0 and 1 produced identical tables.
No timing comparison was made.

The original [EXP065 notes](RESULTS_065.md) incorrectly inferred that
partial analyses could never outrank recognized paths. A sufficiently
frequent known piece could push a partial ahead of a recognized word.
Version 2 ranks eligible recognized paths first and restores the original
floating-point order for lexical penalties. It retains generator v1 for
comparison, including the repeated negatives described in
[the sampling review](../REVIEW_064.md). At 2,000 stems, default-penalty
known-compound exactness changed from 0.905 to 0.917. Derivation partials
remain frequent. All results are synthetic and support no default change.
