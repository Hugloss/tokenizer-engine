# One-shot compound routing: avoid full-width preparation if unused (EXP025)

**EXP025 measured an already public fast path. No new tokenizer API was needed.**

For one word and only one requested rank, prefer `route_word(word, splitter, encode, decode, top_k=k)`. It calls `splitter.decide(top_k=k)` exactly once, then the original byte-safe `route_decision`. **Important correction after EXP026 source review:** the current `decide` method always invokes `analyze(top_k=16)` for known-word collision detection before slicing its alternatives to k. The one-shot API skips eager snapshot construction, hashing and validation, **not** the full lexical 16-beam computation. It does not create reusable session state.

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

**Important correctness distinction:** The current `route_word(k)` goes through the *same internal 16-beam* as a `prepare_compound()` snapshot, so the two public decisions normally expose identical k-prefix evidence for an unchanged `CompoundTokenizer`. The snapshot performs additional full-evidence validation and may fail on malformed/overridden lexers that a one-shot call does not inspect. Direct `splitter.analyze(top_k=k)` is a **different** API; a truly narrow DP may diverge from slicing a higher-width DP on dense floating-point ties. The EXP025 receipt demonstrates parity on its authored fixture but does not benchmark or validate every caller-supplied tokenizer implementation. See EXP026 for the source-level correction; its optimization does not change `decide`'s 16-beam contract.
