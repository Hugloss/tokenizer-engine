# Reusing derived context and approved expansion templates

This is a task-neutral, standard-library-only optimization for the existing
WSD001/WSD003 contextual sense router. It neither learns meanings nor changes
the expansion policy or historical WSD002 model.

## One original sentence analysis

`ContextDocument.from_text(text)` performs the original Unicode word
extraction and byte-offset accounting, and now also exposes immutable indexes:

- `document.surface_index`: exact casefolded surface → original `TextSpan`s.
  `mentions(surface)` reuses this index instead of scanning all words on each
  lookup. Word order and original codepoint/UTF-8 offsets are unchanged.
- `document.word_start_index`: start-codepoint → word ordinal, already used
  for validated mention lookup, now publicly inspectable.
- `document.byte_offsets`, `document.words`, `document.sha256`: existing,
  explicitly reusable source evidence.

The `surface_index` is a declared **casefold** lookup, not morphological or
semantic normalization. It can conflate spellings with the same casefold
(e.g. `Straße` and `STRASSE`); the returned spans always preserve their exact
original surfaces. A directly constructed legacy `ContextDocument` with
`surface_index=None` retains the old scan behavior. Do not treat this index
as a linguistic sense identifier.

`following_words` no longer creates a copy of the complete trailing word
tuple for every lookahead request; it indexes the existing tuple directly,
stopping at the first punctuation boundary and at the requested bound.

## One reviewed template compilation, multiple render calls

```python
from tokenizer_engine.sense_router import (
    ContextDocument, CompiledExpansionTemplates, ExpansionTemplate,
    render_approved,
)

templates = CompiledExpansionTemplates((
    ExpansionTemplate("travel", "bilade", "körde bil", ("ner", "till")),
    ExpansionTemplate("demolition", "bilade", "mejslade", ("upp",)),
))
assert len(templates.for_mention("travel", "bilade")) == 1
assert len(templates.source_sha256) == 64
doc = ContextDocument.from_text("Jag bilade ner till Europa.")
# Supply actual context-bound RoutedDecision results from WSD001/002:
# output = render_approved(doc, decisions, templates)
```

Construction validates every supplied template exactly once. The public
`templates` tuple and read-only `by_key` index expose the derived facts;
`for_mention(sense_id, surface)` returns only exact-sense, exact-surface
entries. The `source_sha256` hashes the ordered validated declarations,
including provenance, **not** an external publisher source.

The renderer still applies the existing WSD001 guards: context hash, unique
nonoverlapping mention spans, original surface equality, following-word
constraints, and fail-closed conflicting rewrites. A selected sense alone
**never** permits a rewrite. A plain template iterable retains the legacy
one-shot scan implementation, avoiding a mandatory compile/index cost for
small jobs; callers opt in when requests share many templates.

## Evidence and limits

Six additional deterministic tests cover lookup parity, Unicode casefold,
read-only derived indexes, bounded following-word access, exact legacy/compiled
render equality, conflict behavior and once-consumed template generators.
See the [pre-registered two-core synthetic component benchmark](../experiments/context_reuse/RESULTS.md) and its complete raw [receipt](../experiments/context_reuse/receipt.json). Repeated source lookups and repeated rendering are much faster on its fixed synthetic workloads; document construction regresses ~10.6%. This is **not** evidence of improved Swedish semantics or production throughput. No real Swedish corpus or
licensed lexical data has been added. Historical experiment receipts remain
unchanged.
