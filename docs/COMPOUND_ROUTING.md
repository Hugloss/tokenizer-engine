# Compound token-ID routing (experimental)

The **optional, standard-library-only** `tokenizer_engine.compound_routing` module takes multiple reversible lexical analyses and returns one shorter or unchanged token-ID stream. It **does not** train a tokenizer, translate compound meaning, add boundary tokens, or implement a generative language model.

## Reuse a previously computed decision

```python
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.compound_routing import route_decision, route_word

splitter = CompoundTokenizer({"skog": 20, "väg": 20, "arbete": 20, "plats": 20})

# The encoder and decoder may come from an existing SentencePiece processor.
# Encode each component independently. The SAME ordinary decoder is used.
decision = splitter.decide("skogsväg", top_k=8)
result = route_decision(
    decision,
    encode=lambda text: processor.encode(text, out_type=int),
    decode=lambda ids: processor.decode(ids),
)

assert processor.decode(list(result.ids)) == "skogsväg"
assert result.saved_tokens >= 0
assert result.decision is decision          # all lexical hypotheses preserved
for candidate in result.candidates:
    print(candidate.surfaces, candidate.ids, candidate.outcome)

# If a caller does not already have a decision:
other = route_word(
    "arbetsplats", splitter, processor.encode, processor.decode, top_k=8
)
```

The example assumes the caller has instantiated `processor` with a trained model that can byte-exactly encode and decode the input. `processor.encode` and `processor.decode` are callbacks, not imports or dependencies of `tokenizer_engine`. The convenience `route_word` does **one** `splitter.decide` call. For repeated language-processing tasks, compute once and reuse `route_decision` so lexical analysis and scored alternatives are never hidden behind new scans.

## Contract

- `CompoundDecision` carries a bounded top-k lexical ranking, exact surface slices, underlying lemmas, linking edits, codepoint/UTF-8 offsets and whole-vs-compound collisions. Only recognized compound candidates are routed, and identical surface splits are encoded once. The result retains the original `decision` for downstream semantic and morphological scorers.
- `encode(text)` is a deterministic context-free iterable of **nonnegative Python integer IDs**. `decode(ids)` takes a list of IDs and returns a string. Up to `max_token_ids` tokens can be materialized per surface; even infinite generators are rejected after a finite bound. Encoding/decoding callbacks do not have a language-model future-context contract.
- The ordinary whole-word path is always decoded and must reconstruct **exact original UTF-8 bytes**, or the router raises an error. When concatenated component IDs are strictly shorter, they are decoded; if they do not reconstruct, they are rejected, with an explicit reason. Dominated paths are not decoded. Exact bytes do not imply correct morphological interpretation.
- All source candidates are inspectable in `result.candidates`, including an `outcome` of `whole`, `dominated`, `accepted`, `decode_mismatch` or `decode_error`. Duplicate surface partitions are represented once for token comparison; the full lexeme-distinct analyses remain in `result.decision`.
- By default a word known as a complete lexicon entry is **protected against splitting**, even if a compound route would save tokens. This sacrifices some known-compound coverage to avoid forced lexical reinterpretation. `protect_known_words=False` is an explicit research-only opt-out. It does not infer a word's intended meaning from a sentence.
- The selected ID stream is not guaranteed to be the shortest possible segmentation: only the supplied lexical top-k paths are searched. Within this bounded set and an exact deterministic decoder, routes never exceed the whole-word ID count. No inference-time speed gain is implied: extra component encoding is expensive.

## Research evidence and limitations

See [EXP014 protocol](../experiments/compound_multiroute/PROTOCOL_014.md) and [results](../experiments/compound_multiroute/RESULTS_014.md). The authored 93-form holdout showed **no extra token savings from top-8 versus top-1** in four fitted models; the extra encoder calls could reduce throughput. These results have **not** been replayed from an exact clean GitHub checkout, and do not support release promotion. Real Swedish annotation and acquisition rights remain gated by data-index #446 and data-acquisition #562.

The router does not support arbitrary neural encoders that require sentence context, consume only normalized rather than byte-exact text, or use a custom decoder that requires segmentation side information. Such consumers must provide a compatible reversible adapter and separately validate model semantics.
