# EXP044 — Score-only admission before exact ordered-beam path materialization

## Preregistration and scope
Frozen before implementation, benchmark and any timing on 2026-12-14; start from clean GitHub `main` at `097ca7856533c21cea8c7e57103ce41817e643a5` after EXP039 merged. This work extends EXP039 **opt-in** exact sorted beams only; original `beam_strategy="reference"` and `"ordered"` remain unchanged in both output and default behavior. EXP040, EXP042 and EXP043 are independently active and must not be modified.

## Hypothesis
Even after EXP039 removed repeated sorting, its candidate extension constructs a new Python path tuple and full comparison key for every `examined_updates`, including many paths that cannot enter a full `max_k` sorted beam.

The exact original rank key sorts primarily by **descending signed integer score**, then number of constituent parts and source-path metadata. When the destination (position, component count) beam is full, a candidate whose exact score is **strictly below** the lowest stored exact score is provably dominated regardless of later lexicographic ties. It can be rejected *before* allocating the candidate path tuple, not before counted expansion or exact scoring.

## Frozen implementation contract
- Add `beam_strategy="ordered_score_floor"` as a separately opted-in strategy; preserve `"reference"` default, original `"ordered"` behavior and already-published EXP039/EXP034 evidence.
- After computing the **entire original signed integer value**, incrementing and checking `examined_updates`, inspect a state beam's last score **only if** it has exactly `max_k` live entries. If `value < worst_score`, discard without constructing the candidate path or full tie key.
- On `value == worst_score`, **always** evaluate the complete exact tie key and `bisect_right` insertion so stable original order is preserved. On `value > worst_score` continue unchanged.
- Preserve one exact lexical source traversal, all `source_edges`, `ranked` exact scores, original UTF-8/codepoint offsets, fallback, full DP update counts and budget errors. No global mutable cache.
- Validate `beam_strategy` as a literal member of `reference/ordered/ordered_score_floor` (reject booleans and nonstr) and preserve compatibility with `reuse_atomic_scores=True/False`. No backport into original default tokenizer or other experiment families.

## Independent tests
1. Exact full `CompiledStableCompoundRanking` dataclass equality to EXP039 ordered and reference for k=1..16 across original 44-character floating-path counterexample, 128 authored randomized words, duplicate/equal-key source edges and synthetic repeated/frequency-distinct frozen cohorts.
2. Unicode, emoji, NUL, linking s, elided final e, empty/unknown, known whole word, malformed source, invalid UTF-8, max_k/max_edges/max_updates failure and no hidden lexical rescans.
3. Explicit **tie-at-cutoff** fixture so score equality is handled by full original tie order, not silently pruned. Full original work counters must remain equal even when many candidate materializations are omitted.
4. Fixed exact SOURCE hash identities. Both hash seed 0 and 123, original EXP018 math and EXP039 opt-in regression controls.

## Benchmark and decision rule
Reuse the 3 **unchanged** 64-word fictional EXP034/039 source cohorts `sparse_mixed`, `dense_repeated`, `distinct_negative` with `max_k=16`, atomic reuse False. Compare **EXP039 ordered** vs **new ordered_score_floor** full cold per-word compilation. Warm both, run nine interleaved pairs per arm on two pinned CPU cores (prefer [0,1]), `PYTHONHASHSEED=0`, record Python, fixture/source SHA256 and all **27 original paired observations** with per-pair hashes. Negative all-unique and sparse cohorts are mandatory. No selective outlier removal and no conflation with old EXP039 reference-time baseline; current question is incremental speedup **beyond** ordered.

Acceptance: new strategy is useful only if exact results match everywhere and the dense arm improves **>=1.05× over EXP039 ordered**. Over 3% sparse/distinct regression prevents any default adoption. Even if all tests pass, keep `"reference"` and `"ordered"` unchanged and require explicit choice; do not claim new real Swedish, trained tokenizer or LLM improvement. Preserve failed/incomplete runs and negative outcomes. Remove temporary branch CI after exact-checkout qualification, no permanent hosted Actions.

## Evidence interpretation
Synthetic exact Python DP operations only. The proof of safe score cutoff is a property of the frozen ordering, not a proof of Swedish lexical meaning or real-language training efficiency. Memory, model accuracy, next-token causal loss and vLLM throughput remain out of scope.
