# Reusing compound decisions across downstream consumers

Call `prepare_compound()` **once per word** when several downstream tokenizers, sense estimators or diagnostics need the same lexical hypotheses. This module is standard-library-only and does not import neural frameworks, classification domains, or pretrained resources.

```python
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.compound_snapshot import prepare_compound

splitter = CompoundTokenizer({"skog": 20, "skogs": 5, "väg": 20})
snapshot = prepare_compound(splitter, "skogsväg")

shortlist = snapshot.decision_top_k(1)      # no new lexicon scan
candidate_set = snapshot.decision_top_k(8)  # same frozen full-width ranking
all_hypotheses = snapshot.analysis_top_k(16)

assert shortlist.alternatives == snapshot.analyses[:1]
assert candidate_set.alternatives == snapshot.analyses[:8]
assert shortlist.safe.verify_round_trip()
assert shortlist.abstained == candidate_set.abstained
```

For consumers that already have a `CompoundDecision` and only need one comparison, **do not create a second snapshot**. For more than one top-k depth, use snapshot slices to avoid invoking the existing full-width `decide` dynamic program again. Results are immutable and fully inspectable; the caller owns the cache scope and must invalidate stale snapshots whenever the tokenizer dictionary/configuration changes. `word_sha256` hashes only the text, **not** lexicon identity, configurations, source rights or versioning.

If the experimental `tokenizer_engine.compound_routing` module is installed, a sliced decision can be passed directly to `route_decision` together with the caller's existing encode/decode callbacks. The snapshot module does not depend on that optional experiment or require any boundary-marker token.

**Known limitation:** the legacy finite-width floating-point DP can return different tied results for separate k=2 and k=16 runs on specially constructed repeated-character words. A snapshot pins the complete existing `top_k=16` decision once, then slices it; this ensures views are mutually consistent without claiming mathematically exact rankings. Never assume a compound's highest lexical score proves its meaning in context.

[EXP016 measured evidence](../experiments/compound_snapshots/RESULTS_016.md): three requests on 313 authored forms were 1.61× faster with a snapshot; for a single request it was slower. These local measurements are provisional, not verified natural-language or trained-model improvements.
