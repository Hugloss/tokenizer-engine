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
