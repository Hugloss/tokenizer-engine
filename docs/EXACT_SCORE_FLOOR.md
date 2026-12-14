# EXP044 — Score-only pruning in an exact, bounded ordered beam

For repeated highly ambiguous compound paths, callers can opt into a
strict exact-score floor check before materializing a candidate path:

```python
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.stable_compound_rank import compile_stable_compound_rank

model = CompoundTokenizer({"aa":7, "aaa":11, "aaaa":11, "aaaaa":13},
                          max_parts=6)
original = compile_stable_compound_rank(model, "a"*24,
                                        beam_strategy="ordered")
candidate = compile_stable_compound_rank(model, "a"*24,
                                        beam_strategy="ordered_score_floor")
assert candidate == original  # Full original ranked output and source evidence
```

The exact numeric score is always computed and counted in
`examined_updates`. If a destination per-(position,part-count) beam is full
and a candidate's **exact score is strictly lower** than its worst stored
score, the original rank key proves it cannot be selected, even after
the full tie ordering. This method skips only constructing the unused
path tuple and tie metadata. **Equal scores are never eliminated by this
short-cut**, because they still need full stable lexicographic handling.

The original reference and EXP039 ordered implementations remain separate,
unchanged opt-in strategies. No default, byte/Unicode offset, original
source candidate or exposed work counter is modified; no global cache or
trained model is created. EXP034 `reuse_atomic_scores` remains independent.

**Use selectively:** The preregistered EXP044 comparison tests the
incremental end-to-end cold ranking cost *against EXP039's already optimized
ordered mode*, not against the historical full-sorting reference.
Synthetic dense tokenization is not real Swedish morphology, BPE/Unigram
training, word-sense accuracy or causal language-model inference. A
workload-specific benchmark is required before choosing a variant.

[EXP044 frozen protocol](../experiments/exact_score_floor/PROTOCOL_044.md)
explains correctness, two-core timing and regression gates.
