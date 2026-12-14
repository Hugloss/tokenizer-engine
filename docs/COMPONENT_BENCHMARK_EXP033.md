# EXP033 component benchmark — immutable repeated-word streaming batch reuse

This is an isolated **source-reuse CPU component benchmark**, not a
full-language-model or real Swedish morphology leaderboard entry.

| Attribute | Original matched-work evidence |
| --- | --- |
| Source baseline | Merged EXP031 `ee3421541eb4fda709b70e2ee1e0618e19171e8c` |
| Tested source | `bd0ab0bdf79ec2d34af8e4b1ea4648f6fb3be04f` |
| Component | Opt-in `prepare_streaming_batch()` |
| Workload | Authored 16 sparse/3 dense/12 Unicode/16 unknown words repeated 4×, plus 16 all-unique negative controls |
| Hardware | Exactly 2 CPU-affinity cores [0,1] |
| Runtime | Python 3.11.18, hash seed 0 |
| Paired observations | 7 rotated pairs × 5 cohorts, **70 individual timings** |
| Correctness | **408/408 exact** complete snapshot + k3 public comparisons |
| Sparse repeated | **3.075×** |
| Dense repeated | **3.944×** |
| Unicode repeated | **2.980×** |
| Unknown repeated | **2.514×** |
| All-unique negative | **0.953× — 4.7% slower** |
| Physical source callbacks | Sparse 448→112; dense 192→48; Unicode 288→72; unknown 512→128; unique 112→112 |
| Raw evidence | [70 complete ns samples](../experiments/streaming_batch_reuse/receipt_033.json) |
| Protocol | [Frozen preregistration](../experiments/streaming_batch_reuse/PROTOCOL_033.md) |
| Audit | [Source-pinned independent auditor](../experiments/streaming_batch_reuse/audit.py) |
| Original qualification | [Actions #49369973835](https://github.com/Hugloss/tokenizer-engine/actions/runs/49369973835) |
| Verdict | Opt-in for repeated exact words; **do not promote default** |
| Rights | Fully synthetic self-authored forms; no third-party lexical corpus |

Read [experiment results](../experiments/streaming_batch_reuse/RESULTS_033.md)
and [caller API guide](STREAMING_BATCH_REUSE.md) for failure preflights,
strict identity semantics, allocation/cold caveats and limitations.

The first two attempted qualification workflows stopped before measuring
because the synthetic vocabulary used lexemes shorter than the existing
admission rule. These failed runs remain available, and no fabricated
speedups were derived from them. The observed fourfold repetition does
**not** imply that fourfold word repetition exists in real production data.
No Swedish correctness, real SentencePiece throughput, causal LM quality,
transformer training or inference-speed improvement is established.
