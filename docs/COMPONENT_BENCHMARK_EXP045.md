# EXP045 — Public exact cross-source vocabulary intersection reuse

**Component-only, opt-in.** Frozen 2×768-clause entirely fictional
documents with 1,539/1,538 unique word types and 769 shared types,
128 original annotated mentions per document, 256 full-nine-vector
pairs × four independent consumers. Baseline is EXP042's original
source-bound **uncompiled** cross-document comparator; candidate
compiles an immutable common vocabulary once per two sources.

| Frozen paired-workload speedup, baseline ÷ EXP045 | Hash seed 0 | Hash seed 123 |
| --- | ---: | ---: |
| Warm 1,024 cross-document comparisons | **5.3680×** | **5.1119×** |
| Cold 1,024 cross-document comparisons (shared intersection included) | **5.4164×** | **5.1047×** |
| Cold one comparison (shared intersection included) | **0.9641× regression** | **0.9592× regression** |

Python 3.11.18, 2 pinned allowed CPU cores, 9 alternating original
timing pairs per each of 3 scenarios × 2 seeded jobs = **108
unaltered original timings**, exact input/source SHA256 and complete
**512/512** nine-feature output parity per seed. The precommitted
cold four-consumer >1.05× gate passed both runs, but single-use
regression prohibits automatic or default compilation.

[Preregistered protocol](../experiments/compact_source_pair/PROTOCOL_045.md),
[full results](../experiments/compact_source_pair/RESULTS_045.md),
[all original raw timings](../experiments/compact_source_pair/RECEIPTS_045.json),
[independent tamper auditor](../experiments/compact_source_pair/audit.py)
and [consumer guide](COMPACT_SOURCE_PAIR_REUSE.md).

This does not include original document parsing, compact mention
preparation, publisher rights, real Swedish sense prediction,
model-generation quality, causal LM loss or vLLM throughput; do not
rank these component figures with incompatible EXP036/037/042
source-preparation timings.
