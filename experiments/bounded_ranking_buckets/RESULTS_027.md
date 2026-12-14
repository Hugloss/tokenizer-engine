# EXP027 — Failed default adoption; accepted only as explicit opt-in

**Original preregistration:** [PROTOCOL_027.md](PROTOCOL_027.md), based
on the newly merged `39767b5cb24be22bf0c4b0438ef42d885e1c68d0`.
**Pre-opt-in amendment:** [AMENDMENT_027_01.md](AMENDMENT_027_01.md).
The first original run tested replacing the default analyzer; it failed
the frozen no-regression guard. Only then was the source-identical default
restored and the bisect algorithm isolated as a separately selected subclass.
No original receipt, historical EXP026 receipt, or unrelated WSD code changed.

## Exact source, two-core runs

- [Default-candidate exact-checkout run #49320302603](https://github.com/Hugloss/tokenizer-engine/actions/runs/49320302603):
  original `CompoundTokenizer.analyze` vs modified default. **1,096/1,096
  exact full outputs matched**; 5 new tests, 38 original compound/routing tests,
  and 7 EXP026 legacy tests passed. 9 paired rounds in five workloads.
  Raw [default-candidate receipt](receipt_027_default_candidate.json) retains
  90 original timing observations.
- [Explicit opt-in exact-checkout run #49320908279](https://github.com/Hugloss/tokenizer-engine/actions/runs/49320908279):
  original `CompoundTokenizer` vs `BoundedCompoundTokenizer`, while
  `src/tokenizer_engine/compounds.py` was verified source-identical to
  the merged parent. **1,096/1,096 exact public outputs matched**; 6 new,
  38 historical compound, and 7 EXP026 tests passed. 9 paired rounds in each
  of the same five frozen workloads. Raw [opt-in receipt](receipt_027_opt_in.json)
  preserves all 90 separate timings.

Both ran Python 3.11.18, Linux CPU affinity [0,1], hashseed 0, the
frozen authored fixture SHA-256 `7889e5e78032c8f28c21a4e8cdc50f50707eb94544641cde44c3830f7e21c5e8`;
candidate/source SHA256 values and all raw pairs are independently audited.
No model was trained, no copyrighted publisher originals were included.

## Reproduced second-run opt-in measurements

| Component scenario | Original median | Opt-in median | Baseline / opt-in | Complete public parity checks |
| --- | ---: | ---: | ---: | ---: |
| Sparse decisions | 77.836 ms | 82.191 ms | **0.947×** | 480 |
| Dense ambiguous decisions | 3721.538 ms | 612.904 ms | **6.072×** | 56 |
| Unicode analyses | 44.923 ms | 47.771 ms | **0.940×** | 232 |
| Unknown-word decisions | 41.186 ms | 42.464 ms | **0.970×** | 320 |
| Cold tokenizer construction | 17.907 ms | 17.889 ms | **1.001×** | 8 |

**The primary success is dense-path-specific:** 6.086× in the first
run, 6.072× in the separately scoped opt-in replication. All 2,192 total
comprehensive public parity checks passed across two runs.

**The default-deployment experiment is NEGATIVE:** the initial run's
sparse 0.965×, unknown-word 0.968× and Unicode 0.945× regressed.
The separate opt-in likewise regressed for sparse 0.947×, unknown 0.970×,
Unicode 0.940×. These are material limitations, not discarded outliers.
The original benchmark criterion required no >3% sparse/unknown slowdown,
so the default optimization was rejected. Default source was restored
byte-for-byte; opt-in subclass must be selected by a consumer.

## Scope of the observed gain

This speeds only the Python in-memory lexical DP's path-dense ranking.
It does not establish a real Swedish compound segmentation improvement,
general tokenizer throughput gain, WSD accuracy, generation latency,
token count reduction, autoregressive bits-per-byte improvement, or
a default production promotion.

The independent auditor checks all source hashes, fixture identity,
raw timings and medians; the focused tests additionally exercise Unicode,
reproducibility, known-word safe abstentions, and inherited public routing.
