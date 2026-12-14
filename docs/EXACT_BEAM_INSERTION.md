# EXP039 — Explicit ordered beams for stable exact-dyadic compound ranking

The existing `compile_stable_compound_rank` computes exact signed integer
sums of already-rounded binary64 contributions. In reference mode it
re-sorts every per-state list after extending a candidate.

An **opt-in** `beam_strategy="ordered"` preserves the same exact score,
tie ordering and full public candidate lattice, but maintains the bounded
best-k state list in order with `bisect_right` and stores its comparison
keys during compilation. It does **not** create a global cache, change
morphology, reinterpret the input word or touch original `CompoundTokenizer`.

```python
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.stable_compound_rank import compile_stable_compound_rank

model = CompoundTokenizer({"aa":7, "aaa":11, "aaaa":11, "aaaaa":13},
                          max_parts=6)
original = compile_stable_compound_rank(model, "a"*24)
ordered = compile_stable_compound_rank(
    model, "a"*24, beam_strategy="ordered",
)
assert ordered == original                       # Entire public evidence
assert ordered.ranked_top_k(8) == original.ranked_top_k(8)
assert ordered.examined_updates == original.examined_updates
print(ordered.source_edges, ordered.ranked, ordered.byte_offsets)

# Existing EXP034 per-compilation atomic-score reuse remains independent:
compiled = compile_stable_compound_rank(
    model, "a"*24, beam_strategy="ordered",
    reuse_atomic_scores=True,
)
```

All original `source_edges`, `ranked`, exact score units, `max_k`,
`byte_offsets`, `source_edge_count`, `examined_updates`, and
`atomic_score_evaluations` remain public on the returned immutable object.
In ordered mode, internally cached comparison keys are strictly
per-compilation and are discarded after the final ranking is built.
Consumers never have to recalculate lexical analysis for each k-prefix.

**Selection:** Use the original reference mode for existing consumers.
Choose the ordered strategy only when independent profiling demonstrates
that the extra key lists and lookups pay off for your workload. A dense
authored case is not evidence that sparse, Unicode or production workloads
improve. Both strategies preserve the existing `max_edges`/`max_updates`
fail-closed budget behavior.

[Preregistered EXP039 protocol](../experiments/exact_beam_insertion/PROTOCOL_039.md)
records the frozen workload and independent correctness/negative controls.
This is algorithmic Python exact-ranking work; no real Swedish word-sense
accuracy, learned tokenizer, LM quality or vLLM throughput is claimed.
