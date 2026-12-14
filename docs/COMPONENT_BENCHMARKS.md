# Tokenizer-engine — Isolated component benchmarks

This is **not** a leaderboard of complete language models, tokenizer accuracy or compound-segmentation quality. It records source-anchored measured improvements to reusable *components*, including cost tradeoffs and negative results. No result here implies a new generative model beats a public baseline.

## WSD003-L — One indexed lexical lookup versus repeated source scan

| Attribute | Measured / recorded |
| --- | --- |
| Component | Exact lexical surface-to-sense lookup |
| Data | 1,500 fictional forms, 10,000 queries, 75% hits, fixed seed 12033 |
| Baseline | Scan all original forms per lookup (prebuilt sense-id map supplied for free) |
| Candidate | Immutable `SenseLexicon.surface_index`, built **once** |
| Correctness | 10,000/10,000 queries have identical answer tuples |
| Standardization | 2 CPU cores (0,1), Python 3.13.5, 5 paired timing repetitions |
| Median scan time, 10k lookups | 0.259697 s |
| Median indexed time, 10k lookups | 0.010976 s |
| **Steady-state speedup** | **23.6598×** |
| Initial index construction | 0.076903 s |
| **First 10k including build** | **2.955×**, not 23.66× |
| Estimated break-even for build | **3,091.9 lookups** |
| Unfavorable case | Fewer than ~3,092 lookups may favor a one-off scan |
| Inputs/receipts | [Pre-run protocol](../experiments/sense_lexicon/LOOKUP_PROTOCOL_WSD003.md), [complete results](../experiments/sense_lexicon/LOOKUP_RESULTS_WSD003.md), [raw timing JSON](../experiments/sense_lexicon/receipt_lookup_WSD003.json), [independent audit](../experiments/sense_lexicon/audit_lookup.py) |
| Rights | All word forms fictional and independently authored; no external lexical data |
| Release status | Engineering-only benchmark; no real-language tokenizer or WSD model promotion |

The source-derived provenance API exposes this as the **`WSD003:LOOKUP` evidence family**, including its own `LOOKUP_PROTOCOL_WSD003.md`, `LOOKUP_RESULTS_WSD003.md`, `receipt_lookup_WSD003.json`, and `audit_lookup.py`. These are **not** primary WSD003 experiment receipts; no source or performance numbers have been remeasured.

The entry includes **full build cost**, because a cache/index that wins on repeated lookups may lose on short-lived workloads. Every new measured optimization, including an isolated arithmetic or lexical component, should have its own entry with an explicit reference baseline, hardware, corpus, protocol, raw receipt, negative controls and limits. Do not rank incompatible workloads together.

## EXP019 — Word-and-codec scoped reuse of reversible route evidence

This is a **separate, paired, real-checkout component experiment**, not an end-to-end tokenizer model benchmark. See the [frozen protocol](../experiments/route_session/PROTOCOL_019.md), [results](../experiments/route_session/RESULTS_019.md), [nine-pair raw receipt](../experiments/route_session/receipt_019.json), [independent auditor](../experiments/route_session/audit.py), and [verification record](../experiments/route_session/verification_019.json).

| Frozen arm; 313 authored forms, two CPU cores | Direct median | Reuse median | Direct ÷ reuse | Reusable result |
| --- | ---: | ---: | ---: | --- |
| Cheap deterministic byte/ID codec, k=1/3/8/16 | 33.278 ms | 39.004 ms | **0.853×** | **Regression; reject as default** |
| Artificially expensive deterministic codec, k=1/3/8/16 | 161.288 ms | 71.097 ms | **2.269×** | Positive component-only case |
| Cold single-route k=3 | 10.525 ms | 18.252 ms | **0.577×** | **Regression; direct preferred** |

All 1,252 repeated routes have exactly equal selected IDs, original UTF-8 bytes and full candidate evidence between arms. Physical encoder calls decrease 3,724→931 (**−75%**); decoder calls decrease 2,504→626 (**−75%**). Session cache counters expose 2,793 encode hits and 1,878 decode hits. Median results use **nine interleaved pairs each**, with hashes of **all original observations**, not just medians. Source: a completed focused GitHub Actions run on the actual commit (Python 3.14.4, Linux, affinity [0,1]); temporary workflow was deleted after success.

**Caution:** The expensive arm simulates costly codec work by repeating SHA-256, not by running SentencePiece, vLLM or a generative model. Cheap repeated use and cold one-shot use are slower. The only supported admission policy is opt-in reuse when a **single unchanged codec** repeatedly consumes an **identical source word** and measured callback costs make caching worthwhile. No real Swedish, trained tokenizer or causal LM speedup is shown. Do not rank this benchmark with WSD003-L or a full-model leaderboard.

## EXP018 — Exact-dyadic lexical rank reuse (concurrent merged study)

The independently merged EXP018 study introduces an **opt-in** compiled lexical lattice and mathematically stable summation of already-rounded binary64 contributions, not an exact real-logarithm optimizer. Its top-k views reuse a frozen ranking; a 128-word Fraction oracle validates small synthetic examples. Both timing regressions are retained:

| Synthetic lexical workload, 64 words / arm | Old float analyzer | Exact-dyadic compiler | Old ÷ exact |
| --- | ---: | ---: | ---: |
| Sparse | 1.323 ms | 1.923 ms | **0.688× regression** |
| Medium | 31.658 ms | 32.721 ms | **0.968× regression** |
| Dense ambiguous | 1,848.248 ms | 1,807.005 ms | **1.023× modest gain** |

Authoritative independent [protocol](../experiments/stable_compound_rank/PROTOCOL_018.md), [results](../experiments/stable_compound_rank/RESULTS_018.md), [frozen XZ receipt](../experiments/stable_compound_rank/receipt_018.json.xz), [auditor](../experiments/stable_compound_rank/audit.py), and [API guide](STABLE_COMPOUND_RANKING.md). Python 3.13.5, exactly two CPU cores, 9 paired rounds in each of 3 experimental arms. The numerical score semantics differ by design; no improvement in real Swedish morphology, semantic disambiguation, pretrained tokenization or LM inference is established. The legacy scorer remains the default. **Do not rank EXP018, EXP019 and WSD003-L together without identical work and input controls.**

## EXP020 — One lexical source, multiple exact score policies

This is a **separate source-frozen component study**, not a trained-tokenizer or production language-model speed benchmark. Its [frozen protocol](../experiments/policy_lattice_reuse/PROTOCOL_020.md), [full results](../experiments/policy_lattice_reuse/RESULTS_020.md), [original receipt](../experiments/policy_lattice_reuse/receipt_020.json.xz), [independent auditor](../experiments/policy_lattice_reuse/audit.py), [verification record](../experiments/policy_lattice_reuse/VERIFICATION_020.json) and [API guide](POLICY_LATTICE_RERANKING.md) are all preserved.

| Frozen synthetic workload, 64 words × 3 policies | Fresh EXP018 exact compilation / 192 | Reused EXP020 reranking / 192 | Warm component speedup | First use **including** source compile |
| --- | ---: | ---: | ---: | ---: |
| Sparse Swedish-like | 5.954501 ms | 3.652367 ms | **1.6303×** | **0.9543× regression** |
| Medium ambiguity | 101.658417 ms | 31.409185 ms | **3.2366×** | **1.4323×** |
| Dense ambiguity | 5496.152788 ms | 545.277400 ms | **10.0796×** | **2.3060×** |

The initial source build for 64 words costs **2.587290 ms**, **39.567890 ms** and **1838.136963 ms**, respectively. Medians use nine alternating pairs per arm with Python 3.13.5, exactly two CPU cores [0,1], hash seed 0. All **27 raw pairs** and first-use measurements are retained in the original XZ receipt and independently audited. **576/576** full ranking/score/order/source-edge/UTF-8-offset/DP-work comparisons match the frozen EXP018 exact source; 744 separate exhaustive Fraction cases exercise short fictional words. The frozen experiment reports **23/23 focused tests passing** for each of two hash seeds. A complete GitHub checkout was not tested in that run.

**Interpretation:** Savings combine avoiding lexical rescans and different bounded insertion; the experiment did not separately attribute each effect. Sparse first use is **4.57% slower**. The scorer is deliberately opt-in, not a default model change, and no data rights, real Swedish quality, generative bits-per-byte, pretrained model, or vLLM performance claim follows. Do not mix these measurements with EXP018, EXP019 or WSD003-L in a single ranked leaderboard without matched workloads.

## EXP021 — Genuine SentencePiece codec crossover (negative/mixed)

This entry measures the existing optional route-cache component with real SentencePiece C++ BPE/Unigram encoders, **trained only on authored synthetic data**. Unlike EXP019, no artificial SHA-256 callback inflation is used. [Pre-registered protocol](../experiments/real_codec_routing/PROTOCOL_021.md), [results](../experiments/real_codec_routing/RESULTS_021.md), [all 36 paired raw observations](../experiments/real_codec_routing/receipt_021.json), and [independent receipt auditor](../experiments/real_codec_routing/audit.py).

| Real codec; 313 synthetic words | Direct | Reuse | Ratio | Decision |
| --- | ---: | ---: | ---: | --- |
| BPE, four ranked depths | 18.906 ms | 18.690 ms | **1.012×** | Below 1.05× success gate |
| Unigram, four ranked depths | 17.210 ms | 18.040 ms | **0.954×** | Regressed |
| BPE, cold single route | 4.908 ms | 8.989 ms | **0.546×** | Regressed |
| Unigram, cold single route | 4.368 ms | 8.416 ms | **0.519×** | Regressed |

Two pinned CPU cores, Python 3.11.18, SentencePiece 0.2.1, nine alternating pairs per cell; the exact-checkout [GitHub run](https://github.com/Hugloss/tokenizer-engine/actions/runs/49300192246) passed 19/19 focused tests and independently audited the benchmark receipt. Physical codec calls fall 75% in repeated cases, yet there is **no qualified wall-time gain**. All lexical alternatives were dominated and no compound route was selected. No real Swedish segmentation, generative inference throughput, or LM accuracy was measured. **Keep the default router unchanged.**

**EXP021 replication (same frozen code, new paired observations):** three archived reruns [49300363437](../experiments/real_codec_routing/receipt_021.replay_49300363437.json), [49300644488](../experiments/real_codec_routing/receipt_021.replay_49300644488.json) and [49301154696](../experiments/real_codec_routing/receipt_021.replay_49301154696.json) also fail the 1.05× criterion. The four complete runs archive **144 paired observations**. All source/training-text hashes and route-output digests match; serialized SentencePiece model SHA-256s **differ**, so exact model-byte reproducibility is not claimed. A temporary inventory failure when EXP020 source was absent on the branch was repaired and rerun successfully.
