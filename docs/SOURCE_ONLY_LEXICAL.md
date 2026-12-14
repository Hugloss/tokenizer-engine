# Source-only exact compound lexical graphs (EXP022)

**Use this when downstream consumers will evaluate several score policies and do not need a preliminary top-k ranking.** The opt-in standard-library module avoids computing that otherwise discarded first ranking, while preserving the original lexical evidence and UTF-8 bytes.

## Complete example

```python
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.lexical_source import (
    compile_compound_lexical_source,
    rerank_lexical_source,
)
from tokenizer_engine.policy_lattice_rerank import CompoundScorePolicy

splitter = CompoundTokenizer({"skog": 40, "väg": 25}, max_parts=8)
source = compile_compound_lexical_source(splitter, "skogsväg")

# Source owns complete lexical edges and original offsets. It has NO ranking.
assert not hasattr(source, "ranked")
assert source.byte_offsets[-1] == len("skogsväg".encode("utf-8"))

original_policy = CompoundScorePolicy.from_splitter(splitter)
conservative_policy = CompoundScorePolicy(
    max_parts=8, split_penalty=3.0, linker_penalty=0.8,
    edit_penalty=0.5, whole_bonus=1.5, unknown_score=0.0,
)

for policy in (original_policy, conservative_policy):
    ranked = rerank_lexical_source(source, policy, max_k=8)
    for result in ranked.ranked_top_k(8):
        assert result.analysis.verify_round_trip()
```

The original `CompoundTokenizer` and frozen EXP018 `compile_stable_compound_rank` remain available. EXP020's `rerank_compiled_lexical_lattice` also remains unchanged. This source-only interface constructs a *private* compatible view and returns a **complete** ranking; it never exposes an incomplete `CompiledStableCompoundRanking` as a public source.

## Explicit contract

- `CompiledLexicalSource` is an immutable dataclass with `word`, `source_edges`, `source_edge_count` and `byte_offsets`. Construction checks exact UTF-8 byte offsets, graph dimensions, ordered candidate edges and counts once. This is structural validation, **not cryptographic proof of language-resource provenance**.
- `compile_compound_lexical_source(splitter, word, max_edges=50000)` calls `splitter._edges` **once for each Unicode codepoint position**. It preserves linking morphemes, edits, NUL, Unicode characters and EXP018's already-rounded binary64 atomic log score units; it executes no ranking DP. The caller must provide a legitimate `CompoundTokenizer` and retain licensing/lexicon source information externally.
- `rerank_lexical_source(source, policy, max_k=16, max_updates=1000000)` invokes the existing exact EXP020 top-k logic. Max-k 1–16 and update budget 1–100,000,000; overflow rejects instead of silently truncating. Policy penalties must be finite and `max_parts` 2–8.
- Multiple policies can use one frozen source graph. The score contributions are exact additions of *stored IEEE-754 binary64 contributions*, **not exact real logarithms**. Using a source after its original word or dictionary has changed is stale; compile a new one.
- There is **no** automatic language-model tokenization, dictionary upload, word-sense disambiguation, raw byte change, process-global cache or consumer integration. Downstream routing decisions remain explicit and independent.

## Measured engineering tradeoffs

On three fixed **fictional** 64-word workloads with three policies each, the 9-pair cold-first-use benchmark measured **1.18× sparse, 1.90× medium and 4.35× dense** speedups, **including** the cost of constructing the lexical source. The isolated source-build-only observation had much higher gains for dense ambiguity (115.8×), but is a single sample rather than a median or production result. A second complete, unplanned repeat was preserved separately (1.19×, 1.93× and 4.53× cold). No real Swedish, trained tokenizer or LM-quality improvement was evaluated.

See [preregistered protocol](../experiments/source_only_lexical/PROTOCOL_022.md), [results and all receipts](../experiments/source_only_lexical/RESULTS_022.md), [independent auditor](../experiments/source_only_lexical/audit.py), [verification](../experiments/source_only_lexical/VERIFICATION_022.json) and [component benchmark ledger](COMPONENT_BENCHMARKS.md).

## Score-work accounting is not decision identity

EXP034 added an explicit physical `atomic_score_evaluations` counter to
`CompiledStableCompoundRanking`. A **fresh direct** exact compiler
calculates one atomic score for every source edge, so its physical count
equals `source_edge_count` in the default mode.

EXP022's source compiler computes these exact atoms **earlier**, when
`compile_compound_lexical_source` builds the immutable source lattice.
`rerank_lexical_source` then performs **zero additional atomic-score
evaluations**. Its result has the same public ranked decisions, edges, score
units, byte offsets and DP work counts as direct exact compilation under
an identical policy, but `atomic_score_evaluations` records work done
**in the ranking call**, not historical preparation work. Thus a whole
dataclass equality check across these two different pipelines would
misrepresent physical work as decision semantics. Future consumers should
compare ranking evidence independently from physical operation counters.

This change documents a regression-test contract correction, **not a new
benchmark, semantic improvement or altered production code path**. Neither
frozen EXP022 original measurements nor later EXP034 counts are rewritten.
