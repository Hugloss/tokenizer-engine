# EXP049 — Preproject small shared-vocabulary exclusions (negative)

**Status:** correctness qualified, **performance admission rejected**.
Isolated research-only source, not a new default or public package API.

Fictional EXP045 source pair with 1,539/1,538 original vocabulary
types, 769 shared; 3 independent annotation/exclusion cohorts,
256 full-nine-vector comparisons per scenario, two independent 2-core
CPython3.11.18 hashseed jobs. Original **324 raw timing observations**,
9 alternating timing rounds per 3 scenarios/family/seed,
**512/512 complete original feature vectors per cohort per seed**
and full source/fixture SHA256 pins.

| Frozen comparison | Seed 0 | Seed 123 |
| --- | ---: | ---: |
| Unique missing types, **cold 256** | **0.781× regression** | **0.799× regression** |
| Shared missing types, **cold 256** | **0.806× regression** | **0.806× regression** |
| Repeated focus/no missing, **cold 256** | **0.781× regression** | **0.808× regression** |
| Cold single source pair, all cohorts | **0.642–0.645× regression** | **0.616–0.635× regression** |
| Warm repeated 256, all cohorts | 1.022–1.034× (below 1.05×) | 0.986–1.012× |

Every primary required cold arm missed the precommitted
**>1.05×** acceptance threshold. Keep EXP045 original direct
`CompiledCompactSourcePair.compare()`; the rejected optional
projection now resides solely under `experiments/`.
No production heap, model performance or Swedish accuracy claim.

[Original protocol](../experiments/projected_source_pair/PROTOCOL_049.md),
[arithmetic erratum](../experiments/projected_source_pair/AMENDMENT_049_01.md),
[complete negative results](../experiments/projected_source_pair/RESULTS_049.md),
[all original raw receipts](../experiments/projected_source_pair/RECEIPTS_049.json),
[independent receipt auditor](../experiments/projected_source_pair/audit.py)
and [runnable original-method candidate](../experiments/projected_source_pair/candidate.py).
