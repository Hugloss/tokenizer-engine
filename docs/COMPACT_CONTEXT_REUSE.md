# EXP042 — Compact exact context snapshots without full-token copies

The existing WSD006 `PreparedMentionContext` and EXP037 source index
are still the right defaults for single mentions or callers that
explicitly need the full non-focus word sequence. For many pairwise
comparisons involving annotations of **one unchanged document**, use the
new *opt-in* compact source.

```python
from tokenizer_engine.sense_fusion import TextSpan
from tokenizer_engine.sense_router import ContextDocument
from tokenizer_engine.context_document_index import compile_mention_source
from tokenizer_engine.context_features import (
    compare_prepared_contexts, prepare_mention_context,
)
from tokenizer_engine.compact_context import (
    compile_compact_context_source,
    compile_compact_context_from_index,
    compare_compact_contexts,
)

doc = ContextDocument.from_text(
    "Åsa bilade till Europa. Åsa bilade upp källargolvet."
)
mentions = doc.mentions("bilade")

# Start from one original document-word traversal:
index = compile_mention_source(doc)
compact_source = compile_compact_context_from_index(index)
# Or compile both steps at once:
assert compile_compact_context_source(doc).vocabulary == compact_source.vocabulary

# Each compact snapshot reuses the same immutable document counts.
left, right = tuple(compact_source.prepare(m) for m in mentions)
compact_features = compare_compact_contexts(left, right)

# The reference nine-field features remain exactly equal.
original = compare_prepared_contexts(
    prepare_mention_context(doc, mentions[0]),
    prepare_mention_context(doc, mentions[1]),
)
assert compact_features == original

# Derived information is public and read-only.
assert compact_source.source_sha256 == doc.sha256
assert compact_source.index is index
assert isinstance(compact_source.vocabulary, frozenset)
assert compact_source.token_counts["bilade"] == 2
assert left.document_sha256 == doc.sha256
assert isinstance(left.missing_full_types, frozenset)

# Only ask for a complete historical token tuple if a consumer needs it:
assert left.materialize_prepared() == prepare_mention_context(doc, mentions[0])
```

The source `token_counts` is a read-only mapping of original
**case-folded word surface counts**. A word that appears 30 times and
has one occurrence inside the focus remains present; a unique word
whose only occurrence is inside the focus is absent.
The compact mention retains full source Unicode/UTF-8 coordinates,
local word, bigram and character-trigram evidence, and immutable local
sets. Its `full_token_set` property or `materialize_prepared()`
method explicitly reconstructs larger data; calling these repeatedly
can defeat the performance improvement.

For different documents, `compare_compact_contexts` uses general
exact intersection/inclusion-exclusion, not a document hash equality
shortcut. It remains source-bound **but does not authenticate a
manually forged source or review publisher usage rights**.

## Measured tradeoff

[Prespecified EXP042 results](../experiments/compact_context/RESULTS_042.md)
demonstrated **2.82–2.94×** faster cold preparation plus all-nine-feature
comparison for 128 mentions and 256 comparisons in one
2,880-word fictional source, versus composing EXP037 + EXP036.
The separate warm comparison gained **3.37–3.51×**.
However, source compilation plus one comparison regressed to
**0.916–0.922×**. Never enable globally or automatically based on
this synthetic study.

All original raw timing observations, exact public feature parity,
historical experiment-number correction and independent auditors
remain in the study directory. No real Swedish, trained tokenizer or
production memory/throughput claim is established.
