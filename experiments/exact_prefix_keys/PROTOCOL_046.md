# EXP046 — Incremental exact rank-key prefixes and selective path materialization

## Preregistration

Frozen before implementation, timing or examining candidate timing outcomes on 2026-12-14. Exact base: public `Hugloss/tokenizer-engine` at `ae8b14a843ef5b6af930e9bc1621c30eaf9163f3`. EXP039 was merged with opt-in `beam_strategy="ordered"` and 4.7406× dense synthetic gain, while EXP044's strict score-floor shortcut was **rejected** at 1.0298× incremental dense. EXP046 tests a different representation-level reuse strategy and preserves that negative history.

## Hypothesis

For every EXP039 accepted prefix, a complete original structural ordering key already exists in the source state's `rank_keys` list. EXP039 nevertheless rebuilds the candidate key by iterating over **every** element in `path + (edge,)`, and allocates that new path tuple even for candidates that will not enter the destination beam.

Can the next candidate instead use the already retained parent key prefix plus a single precomputed edge signature to construct an **exactly equal** ordering key, and materialize the candidate source-edge path **only if** its complete key actually enters the bounded beam?

## Frozen implementation contract

- Add a distinct, explicit `beam_strategy="ordered_prefix_keys"`. Preserve unchanged `beam_strategy="reference"` default, `"ordered"` source semantics, and all EXP018/027/034/039/044 historical evidence.
- The previous exact-dyadic binary64 contribution arithmetic, full candidate-update budget accounting and integer score remain unchanged. Candidate comparison key is exactly `(-score_units, number_of_parts, structural_tuple)`, with a structural tuple derived by **extending the accepted parent's existing immutable structural tuple by exactly one original edge signature** `(start,end,lexeme,linker,edit)`.
- Each source edge signature may be constructed once per (position,edge) loop and reused across parent candidates, preserving full source-edge identity and order.
- Use `bisect_right` with the full exact ordering key, including lexicographic ties. Candidate source-edge path tuples may be deferred until the entire key ranks within the state capacity; this is **not** EXP044 score-only early pruning. Equal-score candidates still undergo complete ordering.
- Keep immutable complete source candidate graph, integer score units, `source_edge_count`, `examined_updates`, `atomic_score_evaluations`, byte/codepoint offsets, ranked analyses, unknown fallback, finite budgets, and full public `CompiledStableCompoundRanking` equality. No global cache or cross-word metadata.
- Compatibility with `reuse_atomic_scores=False/True`; original import remains standard library only. Do not modify the legacy `CompoundTokenizer`, WSD, streaming, codec routes or concurrent PR #60/#62/#63 files.
- If the incremental-key version duplicates any DP loop, make the extra path opt-in, avoid changing the hot loop of the original reference/ordered strategies.

## Preregistered correctness qualification

- Compare **entire public dataclass values** and all k=1..16 prefixes against both existing strategies across 128 independently authored randomized words, the 44-codepoint float counterexample, known-whole collisions, equal-score and exactly duplicate edge candidates, small k=1 and k=16, all three full frozen EXP034 word cohorts, Unicode/emoji/NUL, linking -s-, elided-e, empty/unknown, and Unicode offset round-trip.
- Count `_edges` per codepoint and prove no source rescan. Count attempted DP expansions and guarantee exact equality even when a candidate path is not materialized. Reject invalid flags, excess budgets and invalid Unicode unchanged.
- Compare constructed full ordering keys to the original `_rank_key` for adversarial paths in a separate correctness control; `bisect_right` must reproduce stable ties.
- Verify previously merged EXP039 focused tests and EXP034 atomic-reuse controls on same checkout, two `PYTHONHASHSEED` values.

## Frozen benchmark

Reuse **unchanged** synthetic cohort generator `experiments/stable_score_reuse/benchmark.py`, names `sparse_mixed`, `dense_repeated`, `distinct_negative`, 64 words each, `max_k=16`, `reuse_atomic_scores=False`. Compare old `"ordered"` vs new `"ordered_prefix_keys"` with full cold per-word compilation **inside** the timer, nine interleaved paired rounds in each arm. Three fixed original fixture SHA-256 values must match EXP039. Run with precisely two CPU-affinity cores (prefer [0,1]), Python version, `PYTHONHASHSEED=0`, original source commit + Git blob pins and independent raw-pair SHA-256 digests. Preserve all 27 original pairs, no pooled medians or outlier deletion. Measure untimed representative `_rank_key` call counts, but do **not** claim them as wall-time gains.

## Gate and stop rule

Only preserve the new algorithm as an **opt-in** API if all exact controls pass and dense full-compiler speedup versus EXP039 `"ordered"` is **>=1.05×**. A sparse or distinct slowdown exceeding 3% is a negative default-adoption control; the default must remain unchanged regardless of the dense gain. If the primary dense gate fails, restore production source to the precise merged EXP039 Git blob, archive original experimental source, tests, all 27 paired timings and failure as negative evidence; do **not** merge the candidate into production. Avoid repeated opportunistic tweaks against the test cohort. Source rights and real Swedish gold remain unqualified; no trained tokenizer or LM inference claims.

## Verification and conflicting research

The source repository is public; independent local tests should use a truly exact checkout or document limitations. A short temporary **branch-only** CI workflow is permitted for Python focused tests/2 CPU benchmark if local exact checkout is not available; remove after qualification. Record both failures and passes. Recheck overlapping PR paths before final merge; preserve concurrent separate research.
