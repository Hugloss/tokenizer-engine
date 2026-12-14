# EXP032 component benchmark — immutable WSD context sets

**Category:** component comparison throughput; *not* tokenizer-quality,
Swedish linguistic accuracy, or causal language-model inference.

| Condition | Primary direct/compiled | Replication | Admission |
| --- | ---: | ---: | --- |
| Warm four-consumer same-mention reuse | 1.0601× | 1.0387× | Warm gain not consistently >1.05× |
| Four-consumer reuse **including build** | 1.0396× | 1.0049× | **Reject general admission:** failed pre-registered gate |
| One-off comparisons (256 fresh compiled pairs) | 0.6323× | 0.6124× | **Cold regression**, remain direct |

Two CPU cores, CPython 3.11.18, hash seed 0, 64 fictional
mention contexts, 256 paired comparisons × four consumers,
nine alternating timing rounds per arm, one preregistered primary plus six
complete, independently preserved incidental replays (**7 unpooled runs,
378 raw observations**). The primary build-inclusive 1.05× gate failed;
unplanned repeats passed it in only three of seven total runs. All seven
one-off controls were slower.
512/512 exact vectors passed per complete execution. Full raw values and
source/fixture identities: [EXP032 results](../experiments/context_set_reuse/RESULTS_032.md),
[protocol](../experiments/context_set_reuse/PROTOCOL_032.md),
[primary receipt](../experiments/context_set_reuse/receipt_032.json)
and [first unplanned replay](../experiments/context_set_reuse/receipt_032_replay1.json),
plus [five further archived complete runs](../experiments/context_set_reuse/REPLAYS_032.json).

**No qualified build-inclusive gain.** This component entry is deliberately
marked mixed/negative, and is not placed into a leaderboard with unmatched
WSD006 preparation, lexical routing, or actual SentencePiece encoding.
