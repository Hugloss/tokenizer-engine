# Optional integer-stable compound ranking

`tokenizer_engine.compound_integer_ranking` is a **separate, versioned** standard-library-only mathematical tool. It is not a trained tokenizer, not an LM, not a correction applied to older EXP008–017 results, and it does not claim true Swedish word-sense accuracy. Use the existing `CompoundTokenizer` and `compound_snapshot.prepare_compound` for ordinary consumers that do not require an explicitly quantized, prefix-stable ranked lattice.

## Integer score and transparent derived evidence

```python
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.compound_integer_ranking import StableCompoundRanker
from tokenizer_engine.compound_routing import route_decision

# Consumer-supplied, legally reviewed dictionary weights; not a model bundle.
lexicon = {"skog": 20, "skogs": 5, "väg": 20, "arbete": 20, "plats": 20}
source = CompoundTokenizer(lexicon)

# Compile dictionary log-weights/penalties once to an explicit integer score.
ranker = StableCompoundRanker(source, digits=12)
profile = ranker.profile
print(profile.fingerprint, profile.compiled_entry_weights)

# Expose all original lexical edges and UTF-8 byte positions for this word.
lattice = ranker.compile_word("skogsväg")
print(lattice.edge_count, lattice.edges, lattice.byte_offsets)

# One full-rank integer DP for any number of separate downstream consumers.
snapshot = ranker.prepare_compiled(lattice)
scores_for_auditing = snapshot.rank_top_k(8)
safe_decision = snapshot.decision_top_k(8)

# Caller-owned model/codec: both encode and decode must be context-free and
# reconstruct original bytes, with no sidecar or boundary marker.
route = route_decision(
    safe_decision,
    lambda surface: processor.encode(surface, out_type=int),
    lambda ids: processor.decode(ids),
)
assert processor.decode(list(route.ids)).encode("utf-8") == b"skogsv\xc3\xa4g"
```

`processor` above is supplied by the consumer and is not imported or instantiated by this package. The default `tokenizer_engine` root import remains standard-library-only.

## Score model, ambiguity and reuse contracts

Each lexeme contributes `round(10**digits * log1p(frequency))`. Every split, linker, edit and whole-word bonus is separately quantized once and combined with exact Python integer arithmetic. The returned `IntegerRankedCompound.integer_score` and `ScoringProfile` make this math inspectable. **Integer exactness holds for this quantized score only**; it is not exact unquantized real-log ranking, calibrated probability or proof of intended word meaning.

`StableCompoundRanker.compile_word` traverses source matching candidates once; `rank_compiled` consumes the immutable compiled edge lattice. For multiple top-k requests, **prefer `prepare` or `prepare_compiled`** over repeated DP: `IntegerCompoundSnapshot.rank_top_k(k)` and `.decision_top_k(k)` are O(k) result slices and do not read trie edges or rederive scores. Original surfaces, Unicode codepoint/UTF-8 byte boundaries, linker metadata and candidate hypotheses are publicly available. Whole-word-vs-compound collisions preserve abstention under the existing `CompoundDecision` contract.

Rankings are stable across k=1..16 under the same compiled profile, including when a recognized score ties the unknown-word fallback; recognized paths precede equal-scored unknown fallback. The precision and full lexical-path tie key are explicit. Source lexical candidates are unchanged from the supplied `CompoundTokenizer`.

**Invalidation:** a snapshot/fingerprint is *not* proof of licensed provenance and should be discarded when the lexicon, penalties, input word or model configuration changes. Public dataclasses are descriptive rather than tamperproof cryptographic attestations. Invalid Unicode, stale/wrong-ranker profiles and explicit edge/DP work budgets fail closed.

## Benchmarks and scientific limits

[EXP018 protocol and audited results](../experiments/integer_compound_ranking/RESULTS_018.md) report 90 randomized small exhaustive oracles, 313 synthetic forms, one 44-character historical ranking counterexample, and **15/15 focused local controls** (39/39 together with previously merged compound tests). The ranked integer objective remained exact for the independent oracle; all original UTF-8 bytes survived.

On 313 authored forms, a final two-core timed comparison measured **14.244 ms** for the *existing float snapshot* versus **20.828 ms** for the new integer snapshot including compilation of all words. Thus this alternative **is slower for ordinary cold use** and is deliberately opt-in. Edge-precompiled integer snapshots measured 13.856 ms, but excluding lexical compilation is a different cost model. Other speedups/regressions including a dense-case 3.20× tie-key micro-optimization were measured and preserved, but that input-specific cache strategy was not promoted. All results are component measurements, not causal LM BPB, real Swedish quality or production inference throughput.

No trained checkpoint, publisher corpus, unpublished source material or real Swedish gold boundary data ships with this method. The original source-identity qualification is still incomplete; the locally reconstructed historical dependency was not an exact clean Git checkout. See the [experiment report](../experiments/integer_compound_ranking/RESULTS_018.md) for all limitations before consuming the new score.
