# Stable exact-additive lexical rankings — optional experimental API

The original `CompoundTokenizer.analyze(word, top_k=k)` remains available with its *historical floating-point* ranking behavior and frozen experiment receipts. If a downstream consumer needs consistent top-k prefixes across several requested widths, use the **separate versioned** `tokenizer_engine.stable_compound_rank` API.

```python
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.stable_compound_rank import (
    compile_stable_compound_rank, score_float_units,
)

splitter = CompoundTokenizer({"skog": 25, "väg": 20, "arbete": 25, "plats": 20})
compiled = compile_stable_compound_rank(splitter, "skogsväg", max_k=16)

# One lexical source pass; no further analysis calls for these views:
print(compiled.source_edge_count, compiled.examined_updates)
print(compiled.byte_offsets)
print(compiled.source_edges)
best = compiled.analysis_top_k(1)
top_three = compiled.analysis_top_k(3)
assert best == top_three[:1]
assert best[0].verify_round_trip()

# Explainability: preserve exact signed binary64 contribution units:
for choice in compiled.ranked_top_k(3):
    print(choice.score_units, choice.analysis.status, choice.analysis.pieces)
```

**Numerical contract:** The scorer converts each already-rounded Python binary64 value (such as `math.log1p(frequency)`) into a signed integer with denominator `2**1074`. Integer sums are associative and retain all binary64 atomic contributions *without additional sum-rounding*. This does **not** make the atomic logarithms exact real-number logarithms, provide semantic probabilities, or guarantee correct Swedish morphological interpretation.

**Graph contract:** `CompiledStableCompoundRanking` is frozen and contains immutable `source_edges`, `ranked`, `byte_offsets`, `source_edge_count`, `examined_updates`, and the compiled `max_k`. Each edge exposes literal surface span, underlying lexeme, linking/edit metadata, atomic score and exact codepoint positions. `CompoundAnalysis` already contains original byte boundaries; codepoint and byte positions are different units. No original text normalization or hidden process-global cache.

**Budgeting:** `max_k` is 1–16 and `max_edges`/`max_updates` explicitly refuse over-budget source graphs; there is no silent partial-list claim. The output is a full-width ranked **list of candidate segmentations from the supplied lexicon/rules** only—not enumeration of all possible words, sentence meanings or causal tokenizer paths.

**When not to use it:** The existing lexical analyzer was faster on sparse and medium-ambiguity authored workloads in [EXP018](../experiments/stable_compound_rank/RESULTS_018.md) (approximately 1.45× and 1.03× runtime versus the new exact version). The dense case only improved ~2%. Do not replace `analyze` unconditionally, claim a full generative-model speedup, or assume better sense predictions. Opt in when stable ranking across widths and inspectable source contributions are valuable.

**Interaction with existing reuse methods:** EXP016 `prepare_compound` and EXP017 routing continue to use original ranking semantics. This module does not automatically replace them. Future adapters must explicitly choose a ranking policy and validate source/decoder boundaries; this prevents a stealth change to historical results and consumer behavior.
