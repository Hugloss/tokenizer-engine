# EXP037 — One source word traversal for multi-mention context preparation

**Category:** exact synthetic context-feature preparation,
not Swedish sense prediction, model tokens or LM inference.

[Preregistered protocol](../experiments/mention_source_index/PROTOCOL_037.md),
[full original results](../experiments/mention_source_index/RESULTS_037.md),
[108 raw paired timings](../experiments/mention_source_index/RECEIPTS_037.json),
[independent corruption-controlled auditor](../experiments/mention_source_index/audit.py)
and [consumer guide](COMPILED_MENTION_SOURCE.md).

| 2,112-word source / 128 original exact spans | Seed 0 | Seed 123 |
| --- | ---: | ---: |
| **Warm 128**, index previously compiled | **10.5881×** | **7.5893×** |
| **Cold 128**, index construction charged | **8.7276×** | **6.2548×** |
| **Cold one**, index construction charged | **0.3562× regression** | **0.2975× regression** |

Two pinned CPU cores [0,1], Python 3.11.18, seed 0/123,
nine alternating paired timing rounds per 3 prespecified workloads,
128/128 full-result parity cases per seed, no missing observations.
Original tested source `9b8f401e59cc2af41cb05202b24b7f76ea28715e`.
The original method's 2×128 full source-word traversals are replaced
with one public immutable derived index, but `full_tokens` still copies
per mention, so this is not O(W+M) and not a production memory claim.
Single-use regression disqualifies default compilation. Keep opt-in.

**Do not rank** against EXP036's Jaccard arithmetic, WSD006 sense
accuracy or SentencePiece coding costs, because work differs.
