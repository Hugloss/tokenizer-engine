# Opt-in compiled mention source: one original word traversal

Use `tokenizer_engine.context_document_index` when **multiple annotated
focus spans refer to the same unchanged `ContextDocument`**. This API
turns the source's already extracted words into a small, public
coordinate/casefold index *once* and reuses it for every mention.

```python
from tokenizer_engine.sense_fusion import TextSpan
from tokenizer_engine.sense_router import ContextDocument
from tokenizer_engine.context_features import prepare_mention_context
from tokenizer_engine.context_document_index import (
    CompiledMentionSource, compile_mention_source,
)

doc = ContextDocument.from_text(
    "Åsa bilade till Europa. Åsa bilade upp källargolvet."
)
mentions = doc.mentions("bilade")

# Default original one-off API remains available and untouched:
direct = prepare_mention_context(doc, mentions[0])

# Explicit opt-in for MANY mentions of the SAME unmodified source:
index = compile_mention_source(doc)
results = tuple(index.prepare(span) for span in mentions)
assert results[0] == direct

# The complete once-derived evidence is PUBLIC and read-only:
assert index.document is doc
assert index.source_sha256 == doc.sha256
assert index.word_count == len(doc.words)
assert len(index.word_starts) == len(index.word_ends)
assert len(index.folded_words) == index.word_count
```

All start/end positions are **original Unicode codepoint offsets**.
Each derived mention's `byte_start` and `byte_end` are obtained from
the original document's existing UTF-8 byte table. Only words completely
before/after the focus are included; annotations need not align to a
single router word. Multiword, punctuation-containing, inside-token,
emoji and NUL spans preserve the original behavior. Exact annotation
surface and coordinate checks remain mandatory.

**What it saves:** the compiler traverses `ContextDocument.words`
**once**; `index.prepare()` then binary-searches the two immutable
coordinate tuples and does not rescan the original word spans.
Repeated casefold work is removed.

**What it does not save:** the historical `PreparedMentionContext`
still exposes `full_tokens` as a complete tuple of all non-focus
source words. It must still be copied per mention; the index is not
a fully compressed source view. It is not a trusted publisher record
or data-rights validator, and it is not a global cache.

### Measured when to opt in

The [EXP037 two-core, independently seeded
study](../experiments/mention_source_index/RESULTS_037.md)
measured **6.25–8.73× faster cold batches** of 128 focus spans in one
2,112-word source, including index construction, and **7.59–10.59×**
warm source reuse. Compiling it for **one** mention caused a
**0.30–0.36× regression**, so **do not make compilation automatic**.
See the exact protocol, raw receipts and independent auditor; the
result is synthetic feature throughput, not semantic model accuracy.
