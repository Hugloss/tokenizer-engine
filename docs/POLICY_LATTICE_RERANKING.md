# Reusing exact compound lexical evidence across scoring policies (EXP020)

This **opt-in, standard-library-only** method derives lexical source edges once and reranks them under several numerical policies. It is not a trained tokenizer, a Swedish word-sense model, a semantic confidence score, or an exact real-logarithm evaluator. Scores are exact sums of the **stored, previously rounded binary64 atomic contributions**.

## API

```python
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.stable_compound_rank import compile_stable_compound_rank
from tokenizer_engine.policy_lattice_rerank import (
    CompoundScorePolicy,
    rerank_compiled_lexical_lattice,
)

# All lexical frequencies and their provenance remain caller-owned.
splitter = CompoundTokenizer({"skog": 40, "väg": 25}, max_parts=8)
source = compile_stable_compound_rank(splitter, "skogsväg", max_k=16)

baseline_policy = CompoundScorePolicy.from_splitter(splitter)
more_conservative = CompoundScorePolicy(
    max_parts=8,
    split_penalty=3.0,
    linker_penalty=0.8,
    edit_penalty=0.5,
    whole_bonus=1.5,
    unknown_score=0.0,
)

baseline = rerank_compiled_lexical_lattice(source, baseline_policy)
conservative = rerank_compiled_lexical_lattice(source, more_conservative)
for result in (baseline, conservative):
    for ranked in result.ranked_top_k(8):
        assert ranked.analysis.verify_round_trip()

# The expensive source graph belongs to the caller, remains unchanged and is
# available for provenance/inspection or additional score policies.
assert source.word == "skogsväg"
assert baseline.source_edges == conservative.source_edges == source.source_edges
```

`CompoundScorePolicy` validates `max_parts` (2–8) and all finite numerical penalties. `rerank_compiled_lexical_lattice` validates bounded `max_k` (1–16) and `max_updates` (1–100,000,000). Budget overflow fails rather than silently truncating the requested ranking. The source must come from an appropriate exact lexical compiler; arbitrary constructed dataclasses are **not authenticated or provenance-certified**.

The original `CompoundTokenizer.analyze()`, `decide()`, `prepare_compound()`, `route_decision()` and `RouteReuseSession` remain independent. This new API does **not** silently plug into routing or infer word meaning. Explicitly decide which numerical ranking and which route you want downstream; keep original text/bytes for reversible decoding.

## When to reuse

Prefer this API when **one word** will be evaluated under **several score policies** and source scanning or ranking is expensive. It computes a new dynamic-programming score for each policy, but does **not** re-run the source lexical scan or `log1p` on edges. Reusing the same source with a different lexical dictionary, word, or changed frequencies would be stale; compile a new source in those cases. A frozen source is a *snapshot*, not a live view.

Do **not** use it as an unconditional replacement for cheap/sparse one-shot requests. In the archived 64-word synthetic sparse arm, source compilation plus one three-policy batch was **4.57% slower** than fresh compilation. Nine paired two-core measurements found warm component speedups of 1.63× (sparse), 3.24× (medium) and 10.08× (dense); these do **not** isolate the contributions of fewer rescans versus bounded insertion, and do **not** measure pretrained LLM inference or Swedish correctness.

## Evidence and limits

- [Frozen preregistered protocol](../experiments/policy_lattice_reuse/PROTOCOL_020.md)
- [Complete results and negative costs](../experiments/policy_lattice_reuse/RESULTS_020.md)
- [Original XZ-compressed raw receipt](../experiments/policy_lattice_reuse/receipt_020.json.xz)
- [Independent receipt auditor](../experiments/policy_lattice_reuse/audit.py)
- [Verification scope and source SHA-256](../experiments/policy_lattice_reuse/VERIFICATION_020.json)
- [Component performance ledger](COMPONENT_BENCHMARKS.md)

The original study reports 576/576 identical ranked outputs against EXP018 and 23/23 local focused tests under each of two hash seeds. The full GitHub repository was **not** checked out and rerun as part of this ledger/guide change. No real Swedish annotation or generative-language-model quality was evaluated.
