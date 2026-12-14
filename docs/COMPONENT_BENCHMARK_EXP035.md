# EXP035 — cold batch reuse crossover and allocation benchmark

This is a **Python lexical component** entry, not a leaderboard of tokenizers,
word-sense models or complete language models. It extends merged EXP033's
opt-in repeated-word batch API without changing any ranking code.

| Attribute | Measured result |
| --- | --- |
| Frozen base | EXP033 main `6bb28df588115dbb58e9eb1bd075b762b10cfc92` |
| Exact tested implementation | `03a841e7c0e2781228649ec728ccc74311b234f0` |
| Environment | Python 3.11.18, 2 CPU-affinity cores [0,1], hash seed 0 |
| Data | Fictional sparse/dense lexicons from EXP033, repetition factors 1/2/3/4/8 and 16 unique + 1 duplicate |
| Timed work | Same full conservative snapshot + k3 decision for **every** occurrence, including cold preparation |
| Original timings | **154** raw nanosecond samples from 7 rotated pairs × 11 cohorts |
| Exact public equality | **718/718** full-snapshot/k3 output comparisons |
| Sparse 1×/2×/3×/4×/8× | **0.952× / 1.745× / 2.418× / 3.030× / 4.758×** |
| Dense 1×/2×/3×/4×/8× | **1.027× / 2.062× / 2.978× / 4.021× / 8.210×** |
| Weak-repeat negative (16 unique + 1 duplicate) | **1.029×** — below 1.05× |
| Earliest measured two-cohort gain | **2 occurrences per distinct word**, not a universal rule |
| Source callbacks | Exactly counted on each arm; unchanged for unique words and reduced with duplicates |
| Separate untimed memory | Six `tracemalloc` Python allocation probes; **not RSS** |
| Policy | Keep explicit opt-in, no automatic default promotion |
| Source rights | Only authored fictional words; no licensed corpus |
| Qualification run | [Original GitHub Actions #49371240183](https://github.com/Hugloss/tokenizer-engine/actions/runs/49371240183) |
| Full raw receipt | [receipt_035.json](../experiments/batch_crossover/receipt_035.json) |
| Frozen plan | [PROTOCOL_035.md](../experiments/batch_crossover/PROTOCOL_035.md) |
| Results and all negative cases | [RESULTS_035.md](../experiments/batch_crossover/RESULTS_035.md) |
| Independent source and timing auditor | [audit.py](../experiments/batch_crossover/audit.py) |

The raw receipt and auditor preserve the sparse all-unique **4.8% latency
regression**, the weak-repeat below-threshold result and both favorable and
unfavorable untimed Python allocation probes. Repeated authored strings do
not establish a natural repetition distribution, Swedish segmentation
accuracy, a generative-language-model improvement, native/peak RSS memory
benefit or production inference speedup. Do not rank EXP035 alongside
different EXP021 or WSD studies without equivalent input and work contracts.
