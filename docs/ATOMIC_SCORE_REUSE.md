# EXP034 — Optional reuse of exact atomic compound scores

The exact-dyadic ranker (EXP018) preserves individual, already-rounded
`math.log1p(frequency)` binary64 contributions as signed integers. Multiple
candidate edges can share the **same positive finite frequency** even when
their original source surfaces, linkers, edits and offsets differ.

`reuse_atomic_scores=True` avoids recomputing that deterministic conversion
within one call. The default `False` path remains source-faithful to EXP018.

```python
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.stable_compound_rank import compile_stable_compound_rank

model = CompoundTokenizer({"aa": 7, "aaa": 11, "aaaa": 11, "aaaaa": 13},
                          max_parts=6)
original = compile_stable_compound_rank(model, "a" * 24)
optimized = compile_stable_compound_rank(
    model, "a" * 24, reuse_atomic_scores=True,
)

assert original.ranked == optimized.ranked
assert original.source_edges == optimized.source_edges
assert original.examined_updates == optimized.examined_updates
assert optimized.atomic_score_evaluations <= original.atomic_score_evaluations

print(original.source_edge_count)           # All original candidate edges
print(original.atomic_score_evaluations)    # Original conversion count
print(optimized.atomic_score_evaluations)   # Distinct source frequencies
```

This changes **only** the number of atomic computations. It does not discard
candidate edges, change source scan count, order or ranking, substitute lexical
identities, or alter the original `CompoundTokenizer.analyze` algorithm. Each
completed `CompiledStableCompoundRanking` remains frozen, and its ranked
alternatives, scoring units, original codepoint/byte offsets and full candidate
lattice remain public.

The cache is an ephemeral dictionary **local to one compilation**; no mutable
process-global state and no unsafe cross-word identity assumptions. It is
keyed by validated numerical frequency. Lexemes with identical values can
share scoring operations without sharing morphological identities.

**When not to enable:** If most source edges have distinct frequencies, the
extra dictionary operations can be slower than direct scoring. The preregistered
distinct-frequency negative control prevents treating favorable repeated-edge
microbenchmarks as general speedups. Keep `reuse_atomic_scores=False` unless
your workload has repeated frequencies and independently verified benefits.

See [preregistered protocol](../experiments/stable_score_reuse/PROTOCOL_034.md)
for test, benchmark and source-identity requirements. This component
optimization does not establish improved real Swedish morphology, WSD precision,
trained BPE/Unigram performance, or LLM generation speed.
