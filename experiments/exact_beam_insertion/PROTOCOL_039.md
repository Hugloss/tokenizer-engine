# EXP039 — Exact-dyadic ranker: ordered bounded beams instead of repeated sorting

## Freeze before implementation and timing

Preregistered on 2026-12-14, anchored to complete GitHub main source commit `3af075605244a93d1dfdce8e7aab855af235bef9`. This file must be committed **before** the implementation and before any timed comparisons. EXP027 investigated Python-binary64 bounded insertion for `BoundedCompoundTokenizer`; EXP039 independently evaluates **exact integer/dyadic scoring** in the separately versioned EXP018+034 ranker. These numeric semantics and data are not interchangeable.

## Hypothesis and narrow scope

`src/tokenizer_engine/stable_compound_rank.py` currently appends every DP candidate to a per-state beam, fully sorts by `_rank_key`, then trims to `max_k<=16`. On path-dense input, this recomputes comparison keys for many already-ranked paths. A per-state sorted list of **cached original full ordering keys** with `bisect_right` may reduce work. The original, exact-dyadic algorithm remains the default.

Introduce opt-in `beam_strategy="ordered"` on `compile_stable_compound_rank`, preserving `beam_strategy="reference"` as default. The ordered implementation:
- Preserves **exact** signed 2^-1074 units from each already-rounded IEEE-754 score contribution (never reorders arithmetic within a candidate), and the unchanged original `_rank_key` for full score, path count and positional/lexical ties.
- Uses `bisect_right` so ties insert **after** existing equal-ranking entries, matching Python stable sort+trim. Retains the best `max_k` paths per (position, component count), never skips a candidate-count update due to early rejection.
- Retains original source edges, ordered immutable lattice and offsets, `source_edge_count`, `examined_updates`, `atomic_score_evaluations`, unknown fallback, score units, `max_k`, finite-work budget failures and all `ranked_top_k()` slices.
- Supports both EXP034 atomic-score reuse modes `False` and `True`, without changing their defaults or introducing cross-word caches.
- Leaves original `CompoundTokenizer`, EXP027 BoundedCompoundTokenizer, WSD, streaming, other lexical routes and frozen historical experiment files untouched.

## Independent correctness gates

1. Full public `CompiledStableCompoundRanking` dataclass equality between strategies, every `k=1..16` prefix, original UTF-8/codepoint offsets and byte-exact round trip; explicit known-word, unknown, empty, Unicode, emoji, NUL, linked s, and elided final-e tests.
2. Independent EXP018 fraction-enumeration oracle for 128 authored words; preserve the 44-codepoint historic floating counterexample as a regression check.
3. Exactly one source `_edges(word,pos)` call per codepoint in either strategy; no second trie walk. Verify equal DP work counters and `beam_strategy` validation, insufficient budgets, invalid Unicode and hash seed 0/123.
4. Adversarial equal-key insertion order when different complete edges have equal scores/metadata; no silently changed source or result identity.
5. The structural comparator and baseline benchmark must be frozen before measured timing.

## Frozen benchmark

Reuse **unchanged** authored 64-word synthetic workload constructors from `experiments/stable_score_reuse/benchmark.py` (`sparse_mixed`, `dense_repeated`, `distinct_negative`), **without modifying EXP034's originals**. Verify fixture hashes, exact source snapshot, `PYTHONHASHSEED=0`, Python version, exactly two CPU affinity cores (prefer [0,1] if available). Each arm runs nine interleaved paired rounds (reference/ordered, alternating) after one warm-up, raw nanosecond timings and per-pair hashes retained. Source compilation, exact source-edge generation and DP all **inside** end-to-end timers. Test `max_k=16`, atomic reuse False for primary comparison, and record a separate untimed atomic-reuse True correctness check. No outlier removal, pooled runs, or timelimit-as-success.

## Acceptance and negative evidence

- Require exact public equality and successful independent audit; require **>=1.05x dense full-compiler** gain for a useful opt-in implementation. Report all three arms and preserve regressions, cold build costs and failed/interrupted attempts.
- Even with favorable dense results, keep the old `beam_strategy="reference"` default, since synthetic dense word paths and real Swedish/LLM inference have different distributions. A >3% sparse or distinct slowdown is a *material* negative outcome, not a result to ignore.
- Inspect cost counters separately from runtime. No independent Swedish labels, new tokenizer model, causal LM inference, bit-per-byte, downstream prediction, or model-promotion claims.

## Concurrent changes and CI limits

No PR is currently open at preregistration. EXP039 owns only stable exact ranking, new tests/docs/experiment. Recheck live PRs before merging. Prefer local short tests; if an exact source checkout is not available, use **one short temporary branch-only** GitHub workflow to qualify and audit, then remove it before merge. Never leave permanent hosted CI for this experiment. Preserve archived observations and original source checksums.
