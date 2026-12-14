# EXP048 — Source-pair compile payback by source size and repetition

**Qualification-only, no production implementation change.** Frozen
cold source-pair crossover using EXP042 direct vs EXP045 explicitly
compiled exact source-pair comparator. Two original 2-CPU
Python 3.11.18 hash-seed jobs, nine alternating pairs per
3 authored source families × 9 fixed repetition counts,
**972 original raw timings**, **512 exact nine-field feature
comparisons per source family/seed**, every unfavorable result retained.

| Cohort | Shared source word types | First observed N with >1.05× in both seeds | N=1 ratios | N=2 ratios |
| --- | ---: | ---: | --- | --- |
| Large overlap | 769 | **2** | 0.954× / 0.933× regressions | 1.622× / 1.628× |
| Large disjoint | 1 | **2** | 0.958× / 0.937× regressions | 1.479× / 1.455× |
| Small overlap | 49 | **4** | 0.851× / 0.844× regressions | 1.016× / 1.028× (not qualified) |

The numbers are **descriptive measured crossing points only**, not a
general or automatic admission policy. Cold pair build is charged
on every timing round; original document and compact mention
preparation are excluded from both matched comparison arms.
No default code changes or hidden cache were introduced.

[Protocol](../experiments/source_pair_crossover/PROTOCOL_048.md),
[full 27-cell positive/negative result matrix](../experiments/source_pair_crossover/RESULTS_048.md),
[all original raw receipts](../experiments/source_pair_crossover/RECEIPTS_048.json),
[independent source-pinned receipt/mutation auditor](../experiments/source_pair_crossover/audit.py).
Do not conflate this experiment with EXP037's source preparation,
EXP045's 1,024-pair comparison, lexical or LM quality benchmarks.
