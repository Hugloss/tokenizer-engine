# EXP036 — C-level set intersection on reused context evidence

**Classification:** qualified opt-in component operation, with negative
one-off control. Default direct WSD006 comparison not changed.

Predeclared two-seed/two-core, three-arm crossover qualified a conservative
optimization of `compare_compiled_contexts`: native intersection
`len(left & right)` on four explicit, immutable, source-owned sets.
Full audit:
[protocol](../experiments/context_intersection/PROTOCOL_036.md),
[results](../experiments/context_intersection/RESULTS_036.md),
[162 exact-checkout raw timings](../experiments/context_intersection/RECEIPTS_036.json),
[162 additional pre-rename raw timings](../experiments/context_intersection/PRE_RENAME_036.json),
[receipt auditor](../experiments/context_intersection/audit.py)
and [consumer guide](CONTEXT_INTERSECTION_EXP036.md).

| Comparison on same synthetic cohort | Seed 0 | Seed 123 |
| --- | ---: | ---: |
| Compiled B / native C, warm 4 consumers | **1.4683×** | **1.4514×** |
| Direct A / native C, compilation included | **1.5786×** | **1.5450×** |
| Direct A / native C, one-off | **0.8519× regression** | **0.8162× regression** |

Each independently seeded job executed 64 fixed Unicode contexts,
256 pairs, four consumers, nine rotated triplets per 3 scenarios,
exactly 2 pinned CPUs, Python 3.11.18; **512** original/nonnative/native
full nine-vector equality controls per job.
Original benchmark source commit:
`0d9de8dd370b7413945fb3c6029753f38a2c735b`.
One-off cold regressions remain visible. No shared or natural-language
tokenizer quality/LM or real-Swedish prediction claim. EXP035 label was
reserved by another concurrent study; this independent experiment was
renumbered EXP036 before qualifying the official receipts.
