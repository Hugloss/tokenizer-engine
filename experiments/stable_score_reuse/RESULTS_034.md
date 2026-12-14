# EXP034 — Reuse exact atomic-score computations

**Status: completed controlled synthetic component experiment; no default promotion.**
[Preregistered protocol](PROTOCOL_034.md) was frozen at commit
`84c266f69fa1a8d752719bd8f13611de23eec3bd` before the opt-in
implementation, test code and timed benchmark. Benchmark source/controls
were frozen before the measured run.

## Source-qualified execution
- Exact GitHub checkout `6838d8d83e3b8f307e2819b879b293fe5f5d29f8`, workflow run
  https://github.com/Hugloss/tokenizer-engine/actions/runs/49371286500 .
- Python 3.11.18, `PYTHONHASHSEED=0`, process pinned to CPU cores `[0,1]`.
- 64 deterministic fictional words × three preregistered arms,
  nine interleaved paired rounds per arm, **27/27 recorded timing pairs**.
- New tests: 7/7 PASS with hash seed 0 and 7/7 PASS with hash seed 123.
  Previous EXP018 numerical tests: 16/16 PASS; frozen-fixture tests 4/4 PASS.
- Entire public full-ranking output, source lattice, byte offsets and DP
  update counts are identical for baseline and reuse in every arm.
- Original EXP018 strict historical source audit separately fails on current
  `compounds.py` source drift; this is **preserved**, not silently classified
  as a mathematical regression or suppressed historical result.

## End-to-end compilation timing: all outcomes retained

| Frozen arm | Median default / 64 | Median opt-in reuse / 64 | Relative speed |
|---|---:|---:|---:|
| Sparse mixed | **1.356291 ms** | 1.365831 ms | **0.9930×**, regression |
| Dense repeated | 752.624670 ms | **750.264381 ms** | **1.0031×**, negligible gain |
| Distinct-frequency control | **4.546744 ms** | 4.582329 ms | **0.9922×**, regression |

All nine raw nanosecond timing pairs per cohort and the source/fixture digests
are preserved in [receipt_034.json](receipt_034.json), audited independently
by [audit.py](audit.py). The runner's timings are a single hosted environment,
not a statistically established production speedup. Median ratios under 1%
must not be treated as demonstrated material improvement.

### Derived work reduction versus observed runtime

| Arm | Original atomic conversions | With local reuse | Reduction |
|---|---:|---:|---:|
| Sparse | 96 | 80 | 16.67% |
| Dense | 4,724 | 192 | **95.94%** |
| Distinct negative | 512 | 512 | 0% |

A 95.94% reduction in atomic conversions translated into only 0.31% change
in full-compiler time in the dense synthetic arm. The ranker's **state/beam
sorting and expansion remain more important bottlenecks**. EXP034 does not
demonstrate a significant end-to-end speed improvement, model-quality gain,
natural-language generalization, or real Swedish morphology accuracy.

## Decision
Leave `reuse_atomic_scores=False` as default. The independently tested
versioned opt-in path and public work counter can be retained for callers
whose workloads and profiling support score reuse. Do not silently change
EXP018 ranking semantics, original receipts, or unrelated streaming/WSD work.

**Historical source audit qualification:** strict source comparison only
succeeds on the archived checked-out implementation identities. Later changes
to experimental modules legitimately cause a strict audit failure; a caller
may run the structural receipt auditor without claiming source exactness.

## Post-measurement independent audit correction (AMENDMENT 034-01)

A deliberately corrupted **nonmedian** timing sample passed the first receipt
auditor because a median-only check cannot attest individual original samples.
This failure was observed in exact-checkout workflow run
`49371720812`; the original completed raw timings and their receipt are
unchanged. [Amendment](AMENDMENT_034_01.md) adds separate canonical per-pair
checksums in [PAIR_DIGESTS_034.json](PAIR_DIGESTS_034.json). These detect
accidental source-receipt drift but are *not* a signature or proof against
deliberate replacement of both files. The repaired test must be rerun before
merge; no timing outcome was dropped or selectively replaced.
