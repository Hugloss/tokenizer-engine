# Reusing derived context — finished two-core synthetic component benchmark

**Experiment:** [protocol](PROTOCOL.md), raw paired [receipt](receipt.json).
Execution: hosted Linux runner with CPU affinity pinned to two available cores,
Python 3.11.18, seed 14030, seven alternating paired samples per arm.
Exact tested source commit: `09c3d5f2b41a2f8246f2e375c79e37fb5f9dbb1f`. Benchmark file Git blob:
`815e691c1f06cd26c1ff9534544254d75c0d8e6b`. Full focused verification: 6 new + 44 existing
WSD tests **50/50 passed**, no skips reported.

| Fixed synthetic workload | Legacy median | Optimized median | Legacy / optimized |
|---|---:|---:|---:|
| 2,048 words, 1,200 repeated surface queries | 280.065 ms | 1.133 ms | **247.231×** |
| Four renders per pair, 32 mentions, 1,502 templates | 19.352 ms | 0.765 ms | **25.313×** |
| Build document and original offsets/index (cold) | 3.153 ms | 3.489 ms | **0.904× (regression)** |
| First template render incl. compiled index build | 4.901 ms | 3.110 ms | **1.576×** |

## Acceptance and negative evidence

- Every independent full-scan mention query and exact renderer output matched
  the new indexed path before timing. Original source codepoint/UTF-8 offsets,
  word spans and document fingerprint also matched the independent pre-index
  builder; tests cover original source bytes and conflict safety.
- **Document construction regressed:** indexed `from_text()` costs ~10.635% more here. Build once for reused queries; do not infer a benefit on one-off reads.
- The cold template case is *not* a tiny one-off example: its fixed input has
  **32 mentions and 1,502 templates**, so compilation already amortizes. No
  claim of cold performance on small workloads follows.
- These synthetic component gains are not tokenizer quality gains, end-to-end
  model throughput measurements, Swedish generalization or calibrated risk.
- No outlier removal and no hidden selected-best runs. All 7 timing values for
  both arms in all four cohorts are retained in `receipt.json`.
