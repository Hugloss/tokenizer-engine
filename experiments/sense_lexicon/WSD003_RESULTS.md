# WSD003 — Sense-aware lexical graph and reviewed surface expansion

**Completed authored engineering diagnostic 2026-12-14; no real-language model or dictionary ingestion.** Adds reusable public `tokenizer_engine.sense_lexicon` while preserving frozen EXP012, WSD001 and WSD002 models and receipts.

## Provenance
- [Preimplementation protocol](WSD003_PROTOCOL.md) committed at `694cfee963d9fe3626bf14b43f6181e7fc6b5bd1`.
- Exact source: `src/tokenizer_engine/sense_lexicon.py` Git blob `fa0f3ff1a4e33a7745837b7828a33a7ace8df2bb`. That is the **post-review** source with immutable public indices and locked fingerprint; the first local draft had a demonstrable mutation defect and was never benchmarked/promoted.
- Test source: `tests/test_sense_lexicon.py` Git blob `6bb055f14d13f63bd9e57e418e35206b76c96b41`. Authored [fixture](fixture.py) Git blob `e938d002585de1129949fe0d0b319d67471ebc12`.
- No external lexical database, proprietary corpus, private company names, pretrained model, heavy library, or licensed file has been embedded. `provenance` strings are supplied by the caller and do not certify legal permissions.

## Behaviors verified

| Control | Result |
| --- | --- |
| Exact `bilade` lookup retains travel and demolition alternatives | PASS |
| `mus` animal/device do not borrow each other's synonyms | PASS |
| Broad class `gnagare` excluded from synonym expansion | PASS |
| `doktor` physician vs academic/related links separated | PASS |
| `Tornet` proper vs `tornet` common remain distinct | PASS |
| `plockning` / `plocka` stay derivational, not synonymous | PASS |
| A→B and B→C do **not** invent A→C | PASS |
| Two `bilade` occurrences may have different externally supplied senses | PASS |
| Exact original text and Unicode/UTF-8 offsets preserved | PASS |
| A reviewed synonym with the wrong following words cannot rewrite | PASS |
| Conflicting inflected replacement templates preserve original | PASS |
| All direct relationships and source/version fingerprints inspectable | PASS |
| Invalid Unicode, unmatched surfaces, missing links and duplicate entries rejected | PASS |
| Fingerprint/read-only indices cannot be reassigned after construction | PASS |

**Negative failure discovered and repaired:** initial `SenseLexicon` publicly exposed a read-only `mappingproxy`, but still permitted a caller to reassign `source_sha256` after construction. The new `__slots__`/sealed assignment policy closes the hole. No earlier experiment baseline or source-hashed receipt was edited.

## Public APIs

```python
lexicon = SenseLexicon(senses, forms, relations, reviewed_expansions)

lexicon.lookup("bilade")                 # both senses, not a guessed winner
lexicon.synonyms("bila.travel")          # explicit direct target senses only
lexicon.relations("mus.animal")          # broader/related/synonym typed edges
lexicon.approved_templates("bila.travel", "bilade")  # vetted forms
lexicon.surface_index                   # reusable read-only derived index
lexicon.source_sha256                   # deterministic source/version fingerprint
lexicon.inventory                       # public counts
```

The existing independent WSD001 `render_approved` remains the only component creating an optional derived rewritten sentence. **The lexicon never rewrites the original sentence.** Any sense decision must come from an external contextual model/rules with separately evaluated quality; these tests inject authored sense evidence and do not show independent Swedish understanding.

## Full focused verification

Exactly **2 CPU cores (0,1)**, Python 3.13.5, 0 failures/errors/skips:

| Source-neutral qualification | Count | Result |
| --- | ---: | --- |
| New WSD003 sense lexicon tests | 16 | PASS |
| New WSD003 lookup/audit tests | 6 | PASS |
| Existing WSD001 source-bound renderer | 15 | PASS |
| Existing WSD002 learned evidence gate | 11 | PASS |
| Existing WSD002 learned/safe bridge | 4 | PASS |
| Existing EXP012 public fusion | 9 | PASS |
| Existing EXP012 benchmark/auditor | 15 | PASS |
| Existing WSD002 receipt auditor | 7 | PASS |
| **Total** | **83** | **PASS** |

The separate [component lookup benchmark](LOOKUP_RESULTS_WSD003.md) records 10,000 exact scan/index parity checks plus five paired timing rounds, **23.6598× steady-state** median gain, **0.0769 s** index build and ~3,092-query estimated build break-even. All raw timing samples are preserved; an independent source/receipt auditor verifies the arithmetic. This is **not** a model-performance promotion.

## Remaining unsolved gaps

1. Real Swedish source rights/versioned sense mapping (e.g. independent public lexical assets) has not been acquired, licensed or imported.
2. Swedish morphology/POS/dependencies and true-context ambiguity prediction are still external, not performed by this lexicon.
3. Synonym suitability requires actual sense-conditioned replacement and inflection evaluation; a `synonym` edge or trained softmax alone is insufficient.
4. WSD002's **distribution-shift failure remains unresolved**, not hidden by this change.
5. The six exploratory EXP012 constructions that require real-context evidence remain negative coverage evidence.
6. Cross-source/lemma/document-disjoint real-world evaluation, generative causal BPB and scaling/memory analysis of large lexicons remain unqualified.

Do not infer production Swedish semantic accuracy from authored engineering tests. The proper next study requires a separate preregistered, independently sourced corpus and repeatable context-sensitive scoring.

See [public architecture](../../docs/LEXICAL_SENSE_GRAPH.md), [preimplementation protocol](WSD003_PROTOCOL.md), [lookup benchmark](LOOKUP_RESULTS_WSD003.md), and [immutable earlier WSD002 results](../learned_sense_gate/RESULTS_WSD002.md).
