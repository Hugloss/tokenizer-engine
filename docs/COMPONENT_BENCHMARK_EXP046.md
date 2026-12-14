# EXP046 component benchmark — incremental exact rank-key prefix reuse

**Category:** opt-in Python exact-dyadic lexical DP performance, **not**
a learned tokenizer, Swedish morphological correctness or LM inference.

Original complete source checkout `0611e07c05d4080960e3904e02ab13b2ba4d7f4f`,
[paired two-core run #49385960179](https://github.com/Hugloss/tokenizer-engine/actions/runs/49385960179).
Python 3.11.18, hash seed 0, two cores [0,1], nine alternating paired rounds
per original unchanged 64-word EXP034 fixture.

| Frozen workload | EXP039 ordered | EXP046 incremental | Ratio |
|---|---:|---:|---:|
| Sparse mixed | **1.427878 ms** | 1.481782 ms | **0.9636× regression** |
| Dense repeated | 153.309971 ms | **81.202169 ms** | **1.8880× faster** |
| Distinct frequencies | 4.677014 ms | **4.646677 ms** | **1.0065×** |

Full original numeric scores, source lattice, lexical work, offsets and
ranked output matched. EXP046 constructs full structural comparison keys
by extending accepted parent metadata, not walking all path elements;
only admitted candidates allocate new edge-path tuples. On the dense
representative word, the old standalone `_rank_key` helper was called
970 times versus 42 times with EXP046; the latter **still builds and
compares keys** and this diagnostic is not a wall-time measurement.

Preregistered dense 1.05× gate passed, **sparse 3% no-regression control
failed**, so keep original `reference` default. Source-bound original
receipt, auditor, negative control and full results:
[EXP046](../experiments/exact_prefix_keys/RESULTS_046.md).
