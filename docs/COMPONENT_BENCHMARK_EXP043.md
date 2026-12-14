# EXP043 — Actual codec-routing reuse over repeated exact batch words

This is a **separate, source-pinned, cold Python lexical/codec component
benchmark**, not a generative-language-model leaderboard entry.
Read the [frozen protocol](../experiments/batch_codec_routes/PROTOCOL_043.md),
[full results](../experiments/batch_codec_routes/RESULTS_043.md),
[seed-0 original receipt](../experiments/batch_codec_routes/receipt_043_seed0.json),
[seed-123 original receipt](../experiments/batch_codec_routes/receipt_043_seed123.json),
[independent original-source and raw-timing auditor](../experiments/batch_codec_routes/audit.py)
and [consumer API](BATCH_CODEC_ROUTE_REUSE.md).

| Attribute | Measured / retained |
| --- | --- |
| Frozen baseline | `main` `3af075605244a93d1dfdce8e7aab855af235bef9` |
| Exact measured Git checkout | `c561eb4989452b1d81e5c1808f7b3f830d9cb22a` |
| Component | Opt-in `CompiledStreamingRouteBatch`: compile `CompiledRouteDepths` once per exact unique word |
| Public semantics | Byte-exact reversible `CompoundTokenRoute` at k1/3/8/16 and known-whole-word protection unchanged |
| Source and rights | Independent authored synthetic forms from frozen EXP033, no third-party text |
| Codec A | Cheap exact reversible byte IDs with actual callback counts, no hashing delay |
| Codec B | Actual C++ SentencePiece BPE 0.2.1, 512 symbols, byte fallback; two original non-identical model-file hashes |
| Hardware and runtime | Python 3.11.18, 2 pinned cores [0,1], hash seeds 0/123 |
| Raw timings | **280** original individual ns values: 2 × 2 codecs × 5 cohorts × 2 arms × 7 rounds |
| Full route equality | **3,264/3,264** full public depth-by-occurrence results |
| Repeated sparse (BPE) | **2.643× / 2.721×** per seed |
| Repeated dense (BPE) | **1.182× / 1.181×** per seed |
| Repeated Unicode (BPE) | **2.641× / 2.630×** per seed |
| Repeated unknown (BPE) | **2.802× / 2.795×** per seed |
| Repeated fourfold callback savings | −75% physical encoder **and** decoder callbacks on each repeated cohort |
| All-unique BPE negative | **1.002×** approximately neutral / **0.943× regression** |
| All-unique byte control | **0.992× / 0.988×** regressions |
| Frozen performance guard | Passed on all repeated cohorts in both codecs and both seeds, no default promotion |
| Exact verification | [GitHub two-seed run #49383791352](https://github.com/Hugloss/tokenizer-engine/actions/runs/49383791352) |

The two BPE model-file SHA256 identities **differ**, despite identical
training-text SHA, trainer options, realized 512-piece vocabulary size
and complete route-output digests. Both are pinned in the original receipts,
not silently replaced by one inferred identical model. Model binaries
are **not archived**, so their reported hashes cannot be independently
recomputed without the exact original bytes. This is a material provenance
limitation and does not invalidate independently verified original Git
source identities, timings or exact outputs.

The optimization does not accelerate a unique-only batch reliably and
does not qualify real Swedish morphology, supervised WSD, causal
language-model loss, a pretrained tokenizer, production inference
or peak heap/RSS memory. Use the opt-in prepared compiler only for the
same exact codec where repeated words or repeated depths justify it.
Do not compare this result with EXP036 Jaccard or EXP037 source-mention
benchmarks without matched work and inputs.
