# Reusing original contextual evidence (WSD006)

These APIs are **standard-library-only**, task-neutral, and caller-owned. They prepare source-derived context tokens once and expose all fields to multiple consumers without a hidden process-global cache. They do **not** infer word meanings, validate publisher rights, train a tokenizer, or license synonym substitutions.

## Public API and exact source spans

```python
from tokenizer_engine.sense_fusion import TextSpan
from tokenizer_engine.sense_router import ContextDocument
from tokenizer_engine.context_features import (
    PreparedMentionContext, ContextPairFeatures,
    prepare_mention_context, compare_prepared_contexts,
)

left = ContextDocument.from_text("Jag bilade till Europa.")
right = ContextDocument.from_text("Jag bilade upp golvet.")
a = left.mentions("bilade")[0]
b = right.mentions("bilade")[0]

# Prepare each original source mention exactly once.
a_context = prepare_mention_context(left, a)
b_context = prepare_mention_context(right, b)

assert isinstance(a_context, PreparedMentionContext)
assert a_context.byte_start == len("Jag ".encode("utf-8"))
assert "bilade" not in a_context.full_tokens  # focus excluded from context
assert a_context.document_sha256 == left.sha256

# Multiple consumers reuse the same immutable snapshots.
pair_features = compare_prepared_contexts(a_context, b_context)
assert isinstance(pair_features, ContextPairFeatures)
assert len(pair_features.vector) == 9
assert pair_features == compare_prepared_contexts(b_context, a_context)
```

The documented feature order is: full-context token Jaccard; ±5-token window Jaccard; exact nearest-left and nearest-right neighbor matches; local bigram Jaccard; local character-trigram Jaccard; exact casefolded focus-form match; relative window-length difference; and relative focus-position difference. All components are symmetric and in [0,1]. **Original Unicode and byte positions are preserved**; derived casefolded tokens are never written back to source text.

The input annotation need not coincide with a whole-word router token. Annotated multiword/symbol-containing focuses are supported when their **exact original codepoint span** matches the source; all overlapped word spans are excluded from context. Compare two snapshots in either order. The optional WSD006 logistic reference uses these feature vectors, but is **not** a per-occurrence lexical sense-ID model and does not populate `SenseInventory` or `compare_contextual_senses`.

## Cost and scope

The original [nine-pair synthetic component benchmark](../experiments/swewic_context_baselines/RESULTS_WSD006.md) reused 128 fictional context pairs across four consumers:

| 512 pair feature comparisons | Median |
| --- | ---: |
| Recompute for every consumer | 9.807 ms |
| Prepare once and compare, build cost included | **4.205 ms (2.33× faster)** |
| Warm repeated compares, build cost excluded | **2.411 ms (4.07× faster)** |

Build-once cost is **not** free. The first preparation had a separate **1.709 ms single observation**, not a median. Small one-shot cases and other corpora were not measured; no model inference speedup is implied.

## Real Swedish evidence qualification

The **real** SweWiC 2.0 pairwise same/different benchmark was trained only on 4,486 original training examples, with cutoff selection from 500 development cases and primary evaluation on 999 exact-pair-clean held-out test cases. The context-feature logistic model achieved **538/999 (53.85%)** versus **500/999 (50.05%)** for always-same and **514/999 (51.45%)** for fixed context Jaccard. Its exact paired majority-baseline comparison was **not significant** (p≈0.115), and the source is not lemma- or domain-disjoint. There is no demonstrated gain in Swedish compound segmentation, generative LM quality, accurate per-mention sense IDs or approved paraphrase expansion.

[Pre-registered protocol](../experiments/swewic_context_baselines/PROTOCOL_WSD006.md), [complete results](../experiments/swewic_context_baselines/RESULTS_WSD006.md), [real numerical source receipt](../experiments/swewic_context_baselines/receipt_WSD006.json), [synthetic raw timing pairs](../experiments/swewic_context_baselines/receipt_reuse_WSD006.json), [source-blob-pinned auditor](../experiments/swewic_context_baselines/audit.py), and the [research atlas](RESEARCH_ATLAS.md) preserve full evidence. Source attribution: Gerlof Bouma/Språkbanken SweWiC 2.0, DOI 10.23695/cxtk-xe95; original train/dev/test license CC BY-SA 4.0. No original publisher sentences or model weights are distributed here.
