# Compound tokenization workflow: one lexical analysis, multiple consumers

This guide composes **existing** task-neutral, standard-library-only APIs. It does **not** create a trained tokenizer, load a dictionary, infer Swedish word senses or require any boundary-marker tokens. All lexical evidence, exact UTF-8 surface positions and alternative analyses remain accessible to the caller.

## Share derived information instead of repeated source scans

```python
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.compound_snapshot import prepare_compound
from tokenizer_engine.compound_routing import route_decision

# Consumer-supplied licensed lexicon / weights; NOT packaged model knowledge.
splitter = CompoundTokenizer({"skog": 20, "skogs": 5, "väg": 20})
word = "skogsväg"

# ONE full lexical DP. Inspect or retain this object for many consumers.
snapshot = prepare_compound(splitter, word)
print(snapshot.word_sha256)                # identifies text bytes ONLY
print(snapshot.analyses)                   # whole/linked lexical alternatives

# Existing SentencePiece or another deterministic reversible token codec.
# Every codec has its own vocabulary, but shares the same lexical snapshot.
# Here `model` is a caller-created SentencePieceProcessor, not a dependency.
decision1 = snapshot.decision_top_k(1)    # zero new lexical scans
decision8 = snapshot.decision_top_k(8)    # same full-width scoring/ranking

first = route_decision(
    decision1,
    lambda surface: model.encode(surface, out_type=int),
    lambda ids: model.decode(ids),
)
second = route_decision(
    decision8,
    lambda surface: model.encode(surface, out_type=int),
    lambda ids: model.decode(ids),
)

# The chosen token IDs alone reconstruct the source word; no marker/sidecar.
assert model.decode(list(first.ids)).encode("utf-8") == word.encode("utf-8")
assert model.decode(list(second.ids)).encode("utf-8") == word.encode("utf-8")

# Exposed evidence and work counters; no hidden re-analysis.
assert first.decision is decision1
assert second.decision is decision8
print(second.candidates, second.encoder_calls, second.decoder_calls)
```

The example intentionally references a user-supplied `model`. Nothing is downloaded or trained here. Both callbacks must operate with one unmodified decoder and preserve original UTF-8 exactly. Some real tokenizers normalize text or attach hidden prefix state; such callbacks will be rejected when their decoded output differs from the original.

## Optional same-codec reuse after profiling (EXP019)

For repeated k-depth consumers of **one word and the same unchanged deterministic codec**, `RouteReuseSession` adds a second layer of explicit reuse: already encoded surface ID streams and decoded-byte verified token streams. The existing `route_decision()` remains the preferred default for cheap codecs and one-off requests.

```python
from tokenizer_engine.route_session import RouteReuseSession

# `snapshot`, `word` and caller-created `model` are from the example above.
# Build a new session whenever word, model or vocabulary changes.
session = RouteReuseSession(
    word,
    encode=lambda surface: model.encode(surface, out_type=int),
    decode=lambda ids: model.decode(ids),
    max_cache_entries=256,
    max_cached_ids=131072,
)
one = session.route(snapshot.decision_top_k(1))
many = session.route(snapshot.decision_top_k(8))
assert model.decode(list(many.ids)).encode("utf-8") == word.encode("utf-8")

print(session.encoded_surfaces)  # read-only reusable token IDs
print(session.decoded_ids)       # read-only verified reconstructions
print(session.stats)             # underlying callback calls, cache hits, budgets
```

All original `CompoundTokenRoute` decision/alternative evidence and per-route logical counters remain unchanged. The *session* reports the actual underlying callback counts. It never shares state across words, codecs, threads or models, and guarantees no thread safety or semantic correctness of a possible split. Callback determinism is required for the session lifetime.

On [EXP019's matched 313-word, two-CPU synthetic experiment](../experiments/route_session/RESULTS_019.md), repeated expensive-codec callbacks fell **75%**, yielding **2.269×** faster routing. **Both negative controls are preserved:** cheap repeated routing became **0.853×** baseline speed, and cold single use became **0.577×**. The expensive callback was an artificial SHA-256 workload, **not** a production tokenizer or generative model. Use direct routing unless real, same-codec repeated workloads justify this cache.

## Contracts and boundaries

- **One source scan per prepared word:** `prepare_compound(splitter, word)` calls `splitter.decide(word, top_k=16)` once. `decision_top_k(k)` does no new analysis. Passing that decision to `route_decision()` does not invoke `splitter` at all. Consumers are responsible for cache invalidation when the lexicon/configuration or source text changes; `word_sha256` alone is not a lexicon or rights identity.
- **Conservative ambiguity:** a recognized complete dictionary word that is also a possible compound defaults to whole-word ID routing. The competing interpretations and the abstention remain accessible for external context models. An explicit `protect_known_words=False` research sensitivity choice is not semantic disambiguation.
- **Decoded bytes, not just component labels:** shorter streams are accepted only after exact reconstruction. Original Unicode codepoint and UTF-8 byte offsets must not be confused; strings with accents, NUL or emoji are preserved.
- **Different models, same lexicon analysis:** component-ID encoding is cached within each `route_decision` operation. Separate models cannot safely share token IDs; they can safely share the immutable lexical snapshot. Do not retain decoded output after lexicon/model changes without validation.
- **Cost:** querying many alternate lexical ranks causes additional component encodes; EXP014 found no advantage for top-8 over top-1 on 93 synthetic held-out forms. EXP016 showed the snapshot is useful for repeated rankings (**1.61× median faster** on 313 authored forms with 3 consumers), but slower for just one request. These are isolated component timings, *not* full generative-model throughput.
- **Meaning is a separate task:** `tokenizer_engine.sense_router` and `selection_bridge` can combine externally scored evidence and explicitly approved paraphrases, but neither directly resolves Swedish compound meaning from token IDs. Never automatically rewrite a sentence solely because a compound segmentation uses fewer tokens.

## Verified controls and scientific status

[EXP017 protocol](../experiments/compound_workflow/PROTOCOL_017.md) freezes the composed workflow. The new [integration tests](../tests/test_compound_workflow.py) exercise two different codecs on one snapshot with only one original analyze call, linked forms, lexical collisions, invalid decoder output, Unicode/NUL, and tied top-k ranks.

EXP012 + EXP014 raw-trained route counts agree in all 764 comparable archived model-word observations; [EXP014 reconciliation](../experiments/compound_multiroute/RECONCILIATION_014_02.md) corrects the former prose typo without modifying archived data. **No real Swedish boundary accuracy, causal model bits-per-byte, calibrated sense quality or production speedup is established.** Independent publisher/source rights remain unverified; see data-index issue #446 and data-acquisition issue #562.
