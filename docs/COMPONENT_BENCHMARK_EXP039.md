# EXP039 component benchmark — Exact ordered-beam insertion

**Component-only, synthetic, opt-in.** Original exact-source run
[#49382950716](https://github.com/Hugloss/tokenizer-engine/actions/runs/49382950716),
CPython 3.11.18, two CPU cores [0,1], hash seed 0, nine paired timings
per cohort and exact full public parity.

| Workload / 64 words | Reference | Opt-in sorted beams | Speed |
|---|---:|---:|---:|
| Sparse | **1.982414 ms** | 2.057640 ms | **0.9634× regression** |
| Dense repeated | 975.509809 ms | **205.778336 ms** | **4.7406× gain** |
| Distinct frequencies | **6.343272 ms** | 6.546035 ms | **0.9690× regression** |

The representative dense word's ranking-key evaluations fell **11,659 →
970** without reducing any original DP expansions (80,559 across the 64
words). The old stable reference strategy remains the default; both negative
controls fail a 3% no-regression policy. This is distinct from EXP027's
float-based source semantics and cannot be ranked as a direct head-to-head.

All original 27 paired observations, input/code identities, full source
checksums, protocol, results and independent audit belong to
[EXP039](../experiments/exact_beam_insertion/RESULTS_039.md). **No
trained tokenizer, real-Swedish word-sense or causal LM quality claim.**
