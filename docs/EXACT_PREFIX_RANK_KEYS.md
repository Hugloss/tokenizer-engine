# EXP046 — Incremental exact rank-key prefixes (experimental)

The exact-dyadic compound ranking engine already retains a bounded
candidate beam and a sorted list of full structural comparison keys.
`beam_strategy="ordered_prefix_keys"` is a new, explicit experimental mode
that **extends the parent's previously accepted immutable structural
comparison tuple by one source edge identity** rather than reconstructing
the entire tuple for every candidate.

```python
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.stable_compound_rank import compile_stable_compound_rank

model = CompoundTokenizer({"aa":7, "aaa":11, "aaaa":11, "aaaaa":13},
                          max_parts=6)
original = compile_stable_compound_rank(
    model, "a"*24, beam_strategy="ordered",
)
incremental = compile_stable_compound_rank(
    model, "a"*24, beam_strategy="ordered_prefix_keys",
)
assert incremental == original  # Full original public source/evidence contract
```

All original candidate edges, scores, exact DP work counts, UTF-8/codepoint
offsets and ranked outputs must stay available. The new implementation only
creates an original source-edge path tuple **after** the complete exact
comparison key is admitted by `bisect_right`. Equal scores and
lexicographic ties are compared normally. The existing `"reference"`
default and the independently measured EXP039 `"ordered"` path remain
available and unchanged.

This is not a new morphological, semantic or learned-vocabulary model.
It is an optional Python component speed experiment. A speedup for
synthetic repeated-character words cannot be interpreted as Swedish
compound correctness or LLM generation speed. Consult the frozen
[EXP046 protocol](../experiments/exact_prefix_keys/PROTOCOL_046.md) and
its fully retained results before using a new strategy.

## Original measured performance and selection

[EXP046 original result](../experiments/exact_prefix_keys/RESULTS_046.md)
qualified a **1.8880× dense** full-compiler gain over EXP039's already
optimized ordered strategy in one fixed 64-word original two-core synthetic
benchmark. The original sparse cohort **regressed to 0.9636×**, while
distinct-frequency source was **1.0065×**. Full frozen numeric public output
remained identical. These are matched paired timing ratios within the
original run; they are not production LM speedups.

**Keep the `"reference"` default, and use `"ordered_prefix_keys"`
explicitly only after profiling a comparably dense workload.** The
incremental full-key construction is not an implicit semantic source
cache and does not invent labels or Swedish word senses.
