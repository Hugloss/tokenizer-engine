# EXP039 — Exact ordered-beam ranking: accepted opt-in dense speedup

**Study status: controlled two-core, synthetic component success for dense
ambiguity; default stays unchanged.** [Original frozen protocol](PROTOCOL_039.md)
committed at `7a36edfcb53b24bf294e68c21f29c87e002e5d36` before
implementation, test code and timing. Exact source was based on main
`3af075605244a93d1dfdce8e7aab855af235bef9`.
The actual timed source commit was
`0118d2a8d93259b5df171be5420d811cc8f41082`. Its
[original exact-checkout run #49382950716](https://github.com/Hugloss/tokenizer-engine/actions/runs/49382950716)
**succeeded**, including all three original experimental arms.

## Correctness and method

`compile_stable_compound_rank(..., beam_strategy="ordered")` uses a sorted
per-state list with precomputed exact original `_rank_key` tuples and
`bisect_right` insertion, retaining stable ordering of equal keys. It is
explicitly **opt-in**. The unchanged default is
`beam_strategy="reference"`. This does not alter source parsing,
original lexical candidates, dyadic score arithmetic or unknown fallback.
The original input, source-edge graph, exact scores, byte/codepoint offsets
and public work counters remain available in `CompiledStableCompoundRanking`.

Tests from the **original complete checkout** passed:
- New EXP039 adversarial/full-dataclass tests **8/8 at hash seed 0** and
  **8/8 at hash seed 123** (including 128 authored randomized cases,
  equal-key duplicates, Unicode/NUL, budgets and source-scan counts).
- Existing EXP018 independent mathematical controls **16/16**.
- Existing EXP034 atomic-score reuse controls **7/7**.
- Benchmark itself verified **exact full public output equality** across all
  64 frozen authored words in each arm, all nine paired rounds and both
  atomic-score modes. `source_edge_count`, `examined_updates` and
  `atomic_score_evaluations` remain unchanged.

## Nine-pair full-compiler timings, two CPU cores

CPython **3.11.18**, `PYTHONHASHSEED=0`, Linux affinity
**[0,1]**, three EXP034-authored frozen 64-word synthetic arms reused
unchanged. One untimed warmup; nine interleaved pairs per arm.
All **27 original timing pairs** and individual SHA-256 digests are retained
in [receipt_039.json](receipt_039.json), independently checked by
[audit.py](audit.py). The archived complete receipt's SHA-256 is
`9786e58833876f9fae44e9a103bb778c1af7b3ddbdbb510e402bb7f1dbcca172`.

| Frozen arm / 64 words | Reference median | Ordered median | Ratio reference/ordered |
|---|---:|---:|---:|
| Sparse mixed | **1.982414 ms** | 2.057640 ms | **0.9634× — regression** |
| Dense repeated | 975.509809 ms | **205.778336 ms** | **4.7406× gain** |
| Distinct frequencies | **6.343272 ms** | 6.546035 ms | **0.9690× — regression** |

The dense source graph has 4,724 source edges and 80,559 examined DP
updates across 64 words; these counts do **not** decrease under the new
strategy. However, the representative dense word's actual `_rank_key`
call count fell **11,659 → 970 (−91.68%)** in the independent **untimed**
instrumentation. This is a plausible explanation for the measured
substantial full-compiler gain; it is not measured end-to-end LM inference.

## Acceptance and negative evidence

The preregistered dense acceptance threshold `>=1.05×` was exceeded
(**4.7406×**); exact result parity passed. But sparse **0.9634×**
and distinct-frequency **0.9690×** are both **more than 3% slower**.
The new strategy is retained as opt-in only. Do **not** replace the default
or claim that dense-path synthetic numbers imply real-world performance.
EXP027's ~6× float-beam comparison and this exact-dyadic ~4.74× test
are different source/semantic workloads and must not be directly ranked.

## Source, boundaries and next evidence gate

This experiment tested original frozen authored paths only, no publisher data
or independent Swedish compound boundaries. Real word-sense accuracy,
BPE/Unigram token fertility, memory overhead, causal autoregressive loss,
production inference latency and vLLM throughput remain **unmeasured**.

The original complete receipt and archived source SHA-256 are independent of
future revisions. A strict source audit of this measurement must continue
to compare against the original recorded Git blobs, not silently approve
a later changed ranker. The new [EXACT_BEAM_INSERTION guide](../../docs/EXACT_BEAM_INSERTION.md)
makes the measured dense/sparse selection tradeoff explicit.
