# EXP032 — Source-bound context-set reuse (opt-in)

WSD006's `PreparedMentionContext` exposes original text/byte coordinates
and source-derived context tuples. Every call to the original
`compare_prepared_contexts()` reconstructs two sets per Jaccard feature.
For multiple comparisons against the **same immutable prepared mention**,
EXP032 avoids these repeated tuple-to-set conversions.

```python
from tokenizer_engine.context_features import (
    prepare_mention_context, compare_prepared_contexts,
)
from tokenizer_engine.context_sets import (
    CompiledContextSets, compile_context_sets, compare_compiled_contexts,
)

# document_a / document_b are ContextDocument instances.
# mention_a / mention_b are exact annotated TextSpan instances.
a = prepare_mention_context(document_a, mention_a)
b = prepare_mention_context(document_b, mention_b)

# Default one-off comparison; no extra per-mention compilation:
direct = compare_prepared_contexts(a, b)

# Opt in only when the same mentions serve multiple pair comparisons:
cached_a = compile_context_sets(a)
cached_b = compile_context_sets(b)
reused = compare_compiled_contexts(cached_a, cached_b)
assert reused == direct
assert reused.vector == direct.vector

# Public, inspectable derived evidence:
assert cached_a.source is a
assert isinstance(cached_a.full_token_set, frozenset)
assert isinstance(cached_a.window_token_set, frozenset)
assert isinstance(cached_a.local_bigram_set, frozenset)
assert isinstance(cached_a.local_char_trigram_set, frozenset)
```

All derived values are immutable; there is **no global cache**, document
rescan or external lexicon. No cross-document cache invalidation protocol is
needed because each compiled instance retains its exact source snapshot.
Callers must create new instances if their prepared source values change.

This is not a trusted publisher data source: callers are responsible for
ensuring a prepared mention's original annotations and rights are valid.
A caller can explicitly construct a forged source snapshot, which the
library cannot authenticate.

Do not automatically compile a mention for a one-off comparison:
construction can cost more than the set conversions it saves.
Performance is input-dependent. The **historical** [EXP032
protocol](../experiments/context_set_reuse/PROTOCOL_032.md) and original
receipts benchmarked the prior Python membership-counting implementation,
which is preserved in that original exact-checkout commit. The current
[EXP036 optimization](CONTEXT_INTERSECTION_EXP036.md) now counts Jaccard
intersections via native frozenset operations. It still reuses all four
source-derived sets, but **allocates a small temporary intersection** per
Jaccard feature; it does not promise zero allocation per comparison.
That second optimization has its own [two-seed exact-checkout
results](../experiments/context_intersection/RESULTS_036.md) and a
remaining one-off regression.

Neither feature-vector parity nor latency improvement proves improved
Swedish word-sense disambiguation, compound segmentation, generative model
compression, or inference speed. WSD006's real Swedish outcome remains a
separate and not statistically significant supervised-language result.
