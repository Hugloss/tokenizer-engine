# One-shot compound routing: avoid full-width preparation if unused (EXP025)

**EXP025 measured an already public fast path. No new tokenizer API was needed.**

For one word and only one requested rank, prefer `route_word(word, splitter, encode, decode, top_k=k)`. It calls the source lexical analyzer **once at that exact k**, then the original byte-safe `route_decision`. It does not prepare a wider k=16 snapshot and does not create any reusable session state.

```python
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.compound_routing import route_word
from tokenizer_engine.compound_snapshot import prepare_compound
from tokenizer_engine.compiled_route_depths import compile_route_depths

splitter = CompoundTokenizer({"skog": 20, "väg": 20})
word = "skogsväg"

# For one k=1 request, use the public one-shot path.
one = route_word(word, splitter,
                 lambda text: codec.encode(text, out_type=int),
                 lambda ids: codec.decode(ids),
                 top_k=1)
assert codec.decode(list(one.ids)).encode("utf-8") == word.encode("utf-8")

# Only build a full lexical snapshot when several consumers need it.
snapshot = prepare_compound(splitter, word)
compiled = compile_route_depths(snapshot,
                 lambda text: codec.encode(text, out_type=int),
                 lambda ids: codec.decode(ids),
                 depths=(1,3,8,16))
assert compiled.route(1).ids == one.ids  # This is observed here, not a universal proof.
```

The **one-shot k1/k3 complete public routes matched the eager top16-subset route** for every 93 test forms under four SentencePiece models in [EXP025](../experiments/one_shot_routes/RESULTS_025.md). Repeated route-depth consumers can still benefit from `CompiledRouteDepths`, which uses a single full checked route and provides inspectable decisions without repeated codec calls. The two workflows solve different performance problems and neither changes the default.

**Measured full one-shot cost:** Direct k1 is around **1.17–1.19× faster than eager top16 k1**; both are **~14–17× slower than ordinary C++ SentencePiece encode+decode** when lexical preparation and exact routing are counted. The model was trained solely on historical authored synthetic Swedish-inspired data. Do **not** make a production LM-quality, generative inference or semantic correctness claim from these results.

**Important correctness condition:** A narrow k-beam and a sliced higher-k beam may choose different tie paths on other, especially dense ambiguous, lexicons. No system-wide parity guarantee is proven by EXP025. If exact compatibility with a previously compiled k16 result is required, use that existing snapshot and its `decision_top_k(k)` view instead of silently substituting `route_word(k)`.
