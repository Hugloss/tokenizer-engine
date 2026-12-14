# EXP045 — Reuse one exact cross-document vocabulary intersection

When many independently annotated mentions refer to the **same two
already compiled, unchanged document sources**, use this explicit
source-pair snapshot instead of repeatedly rebuilding the same large
vocabulary intersection for every pairwise Jaccard measurement.

```python
from tokenizer_engine.sense_router import ContextDocument
from tokenizer_engine.compact_context import (
    compile_compact_context_source,
    compare_compact_contexts,
)
from tokenizer_engine.compact_source_pair import (
    CompiledCompactSourcePair, compile_compact_source_pair,
)

a = ContextDocument.from_text("Åsa bilade till Europa. Åsa bilade upp golvet.")
b = ContextDocument.from_text("Vi bilade till Norge. Vi bilade upp källaren.")
source_a = compile_compact_context_source(a)
source_b = compile_compact_context_source(b)

# Compile the original document-to-document vocabulary overlap ONCE.
pair = compile_compact_source_pair(source_a, source_b)
assert isinstance(pair, CompiledCompactSourcePair)
assert pair.common_type_count == len(pair.common_vocabulary)
assert pair.common_vocabulary == source_a.vocabulary & source_b.vocabulary
assert pair.left_source is source_a
assert pair.right_source is source_b

left = source_a.prepare(a.mentions("bilade")[0])
right = source_b.prepare(b.mentions("bilade")[1])
original = compare_compact_contexts(left, right)

# Many subsequent pair comparisons reuse that *same public evidence*:
optimized = pair.compare(left, right)
assert optimized == original
assert pair.compare(right, left) == original
```

All nine public `ContextPairFeatures` values remain exactly equal,
including whole-context set Jaccard, local token/bigram/char-trigram
features and relative positions. Unlike an implicit global cache,
the sources, common vocabulary and their identity constraints are
public and explicit. A separately compiled copy of a document, even
one with an identical SHA256, requires an independently compiled
pair snapshot; source identities are checked, not guessed.

The original `compare_compact_contexts` is unchanged for one-off
and arbitrary different-source comparisons. Compiling a pair for only
one comparison is still slightly slower in the frozen 2-core test.

[The original EXP045 protocol and complete results](../experiments/compact_source_pair/RESULTS_045.md)
measured **5.10–5.42×** faster 256-pair × four-consumer
cross-document comparisons across two independent seeded jobs,
including pair compilation in the cold version; one-off comparisons
regressed to **0.959–0.964×**. Full raw timing pairs, original source
hashes, exact nine-field parity and independent auditor are retained.

**Only synthetic component comparison latency was measured.** Neither
real Swedish word-sense accuracy, model tokenization, peak memory,
language-model loss nor vLLM inference benefit has been established.
