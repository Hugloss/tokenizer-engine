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
