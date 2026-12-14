# EXP036 — Faster exact contextual-feature reuse using native intersection

The opt-in `tokenizer_engine.context_sets` comparator has been optimized
for repeated comparisons. It still uses caller-visible, immutable
`CompiledContextSets` values and retains original codepoint/UTF-8 source
evidence. The only internal change is native set-intersection counting
instead of Python membership scanning.

```python
from tokenizer_engine.context_features import (
    compare_prepared_contexts, prepare_mention_context,
)
from tokenizer_engine.context_sets import (
    compile_context_sets, compare_compiled_contexts,
)

# The caller supplies ContextDocument instances and exact TextSpan annotations.
prepared_a = prepare_mention_context(document_a, mention_a)
prepared_b = prepare_mention_context(document_b, mention_b)

# Default for one-off work: no additional compilation cost.
direct_result = compare_prepared_contexts(prepared_a, prepared_b)

# Explicit opt-in for MANY pairwise consumers of unchanged mention sources:
compiled_a = compile_context_sets(prepared_a)
compiled_b = compile_context_sets(prepared_b)
reused_result = compare_compiled_contexts(compiled_a, compiled_b)
assert reused_result == direct_result
assert compiled_a.source is prepared_a
assert isinstance(compiled_a.local_char_trigram_set, frozenset)
```

Public data includes the original prepared source and all four immutable
whole-token, window-token, local-bigram and local-char-trigram sets;
there is **no global cache**, re-reading of text, hidden source identity,
implicit normalization or trained model.

The comparison now creates a *short-lived intersection set* per Jaccard
feature but no new sets of the source token tuples. The first call to
`compile_context_sets` still allocates four source sets, and a one-off
comparison remains slower than using `compare_prepared_contexts`
directly. Keep this explicit optimization off unless a real caller can
reuse the same compiled mentions repeatedly.

The [frozen EXP036 benchmark](../experiments/context_intersection/RESULTS_036.md)
found **1.45–1.47×** improvement over EXP032's warm compiled comparison,
and **1.54–1.58×** over the direct method including compilation at 256
pairs × four consumers, on two independently seeded exact-checkout
two-CPU runs. One-off comparisons regressed to **0.82–0.85×**.
The complete raw receipts, source pins, independent audit and original
study-identifier correction are all in the experiment directory.

These are isolated feature-operation timings, not a model quality,
Swedish semantic, compound segmentation, or generative inference result.
