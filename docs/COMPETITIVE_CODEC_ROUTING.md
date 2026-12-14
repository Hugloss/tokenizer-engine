# Actual competitive codec routing and cost (EXP024)

This document evaluates existing **public APIs**, not a new tokenizer architecture.

On the exact preregistered EXP012 synthetic Swedish-inspired train/validation/test forms, the public `tokenizer_engine.compound_routing.route_decision()` reproduces the same exact token count as EXP012's adaptive min-of-whole-or-components for all six actual SentencePiece BPE/Unigram model configurations. The complete per-item evidence is preserved in [EXP024's original XZ receipt](../experiments/competitive_codec_routes/receipt_024.json.xz), with [full results](../experiments/competitive_codec_routes/RESULTS_024.md).

## Consumer workflow

```python
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.compound_snapshot import prepare_compound
from tokenizer_engine.compound_routing import route_decision
from tokenizer_engine.compiled_route_depths import compile_route_depths

# Caller supplies their own licensed tokenizer model and lexical weights.
# This code does not import SentencePiece or private publisher data.
splitter = CompoundTokenizer({"skog": 20, "väg": 20})
word = "skogsväg"
snapshot = prepare_compound(splitter, word)  # one original lexical scan

# For a single request, prefer direct routing; no extra caching policy.
first = route_decision(
    snapshot.decision_top_k(1),
    lambda s: model.encode(s, out_type=int),
    lambda ids: model.decode(ids),
)

# Use the opt-in compiled API ONLY for multiple rank consumers:
compiled = compile_route_depths(
    snapshot,
    lambda s: model.encode(s, out_type=int),
    lambda ids: model.decode(ids),
    depths=(1, 3, 8, 16),
)
for k in compiled.depths:
    route = compiled.route(k)  # no new encode/decode or lexical scan
    assert model.decode(list(route.ids)).encode("utf-8") == word.encode("utf-8")
    print(k, route.source, route.saved_tokens, route.candidates)
```

All derived candidate/routing evidence is exposed as part of the immutable public result: no hidden cross-model ID cache. Models may choose different routes for the same source lexical analysis; the full route plan is scoped to the unchanged model+word, and its eager highest-rank checks may reject a malformed candidate that a lower-rank standalone request would never inspect.

## Measured boundaries

- BPE512 hybrid same-model public routing reduces 194→191 held-out tokens on three authored synthetic words, exactly matching EXP012's min-of-two. No extra tokens are saved by k16 over k1 on this cohort. In contrast, the BPE384 hybrid model **worsens** 215→218 tokens relative to the independent raw BPE384 whole-word baseline; Unigram has unequal realized raw/hybrid vocab sizes and no within-model routing savings.
- If the caller needs only one word's routing, the **complete** initial `prepare_compound + route_decision(k3)` run costs approximately **13–16×** ordinary SentencePiece encode+decode on the tested 93-word cohort. This is the relevant overhead for the majority of one-shot consumers; don't claim a speed win from the token savings.
- With lexical snapshots **already prepared** and four explicit rank consumers per word, EXP023's compiled route strategy beats four fresh routes **1.48–1.58×** in the tested six model arms. No production inference claim follows because the shared lexical preparation cost is excluded from that *specific* comparison.
- A corrected morphology split is not a correct sense or generative tokenization guarantee; existing source gold and rights reviews are separate. See data-index #446 / data-acquisition #562 for the still-blocked CoDeRooMor evaluation.

Neither the tokenizer root package nor its existing routing defaults are changed by EXP024.
