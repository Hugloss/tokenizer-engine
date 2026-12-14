# Compiled marker-free compound routing for multiple depths — EXP023

**Use only when multiple consumers request several ranked-depth routes on the *same* word and deterministic codec.** Unlike EXP019 `RouteReuseSession`, which caches callback results but reconstructs each route, `compile_route_depths()` evaluates the full bounded candidate route once and makes all requested prefix results available for direct lookup.

```python
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.compound_snapshot import prepare_compound
from tokenizer_engine.compiled_route_depths import compile_route_depths

splitter = CompoundTokenizer({"skog": 20, "väg": 20})
snapshot = prepare_compound(splitter, "skogsväg")  # ONE lexical DP

# Caller-created deterministic reversible tokenizer codec; no model is loaded.
compiled = compile_route_depths(
    snapshot,
    encode=lambda surface: processor.encode(surface, out_type=int),
    decode=lambda ids: processor.decode(ids),
    depths=(1, 3, 8, 16),
)
for depth in compiled.depths:
    route = compiled.route(depth)  # No encoder, decoder or lexical callback.
    assert processor.decode(list(route.ids)).encode("utf-8") == snapshot.word.encode("utf-8")
    print(depth, route.candidates, route.encoder_calls, route.decoder_calls)

# All expensive derived information is inspectable.
print(compiled.full_route, compiled.routes)
print(compiled.physical_encoder_calls, compiled.physical_decoder_calls)
```

All derived `CompoundTokenRoute` objects match independently calling the original `route_decision(snapshot.decision_top_k(k))`, **including logical per-call counters**. Physical call counters on the compiled plan reflect only the one actual full-depth callback pass. The plan holds immutable route dataclasses, not hidden mutable internal lists or an application-global cache.

The caller must supply a real `CompoundSnapshot` from `prepare_compound` and one unchanged codec. Recompile when input word, vocabulary, source lexicon or semantic policy changes. A manually forged snapshot is **not cryptographically authenticated**. A future higher-rank invalid candidate can reject eager precompilation that a standalone lower-rank call would not inspect; the direct API retains its original behavior.

[EXP023 completed experiment](../experiments/compiled_route_depths/RESULTS_023.md) measured **1.167× BPE / 1.096× Unigram** repeated-depth speedups on synthetic training with exact parity, but **0.511× / 0.480× cold regressions**. The principal SentencePiece fixture selected only whole-word routes. It did **not** show improved Swedish language quality, BPE token fertility, causal model loss or vLLM inference. Use direct routing unless repeated-depth demand is proven.
