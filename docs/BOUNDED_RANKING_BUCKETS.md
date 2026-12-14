# EXP027 — Bounded stable compound ranking (explicit opt-in)

When a lexicon admits many overlapping paths to each DP state, the original
`CompoundTokenizer.analyze` repeatedly sorts each up-to-16-path bucket after
each insertion. The opt-in `BoundedCompoundTokenizer` instead retains the
*same original comparison key* and uses `bisect_right` to insert each new
candidate after previous equal keys, trimming at the identical k limit. The
original arithmetic and tie behavior are retained.

```python
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.bounded_compounds import BoundedCompoundTokenizer

lexicon = {"skog": 20, "väg": 15, "tele": 80, "fon": 100}
default = CompoundTokenizer(lexicon)       # unchanged production default
dense = BoundedCompoundTokenizer(lexicon)  # explicitly requested

assert default.analyze("skogsväg", top_k=16) == dense.analyze(
    "skogsväg", top_k=16
)
assert default.decide("skogsväg", top_k=3) == dense.decide(
    "skogsväg", top_k=3
)
```

All existing public consumers that take `CompoundTokenizer` (including
`route_word`, lexical snapshots and compiled depth routing) accept this
subclass because it inherits the original interface. Neither tokenizer
contains a global mutable cache, and the original source trie is traversed
once for the word in each analysis call. The private bounded DP rank keys
exist only for the lifetime of that analysis. Returned `CompoundAnalysis`
and `CompoundDecision` objects retain complete inspectable scores,
segmentation, Unicode and byte offsets, linker/edit evidence and abstentions.

**Measured component tradeoff:** two independent exact-source synthetic
comparisons found dense words **6.086× and 6.072× faster**, 1,096 exact
public result equalities per comparison, on two CPU cores. But the opt-in
subclass was slower on sparse (0.947×), Unicode (0.940×) and unknown-word
(0.970×) input. Original construction cost was effectively unchanged.
These results do **not** justify automatic selection. Prefer the original
`CompoundTokenizer` for normal input; only instantiate this class for
measured path-dense workflows where the speed/cost tradeoff is acceptable.

[Preregistered protocol](../experiments/bounded_ranking_buckets/PROTOCOL_027.md),
[amendment (before opt-in run)](../experiments/bounded_ranking_buckets/AMENDMENT_027_01.md),
[complete results and failed default-adoption decision](../experiments/bounded_ranking_buckets/RESULTS_027.md),
[both original raw receipts](../experiments/bounded_ranking_buckets/receipt_027_opt_in.json).
Source is wholly synthetic. This is not a segmentation quality, trained
language-model performance, multilingual WSD or real-Swedish improvement.
