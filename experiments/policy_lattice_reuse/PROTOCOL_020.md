# EXP020 — Reuse lexical source edges across exact score policies

**Frozen before implementation, fitting or timing.** Base merged EXP018/main commit `a6cec76275d17f22b27e89610fb12c03a62a2bcf`. Open route-cache PR #26 owns its own route/session implementation. All changes here are **new-only** `tokenizer_engine.policy_lattice_rerank` plus `experiments/policy_lattice_reuse/` and an opt-in API guide. No modifications to original `tokenizer_engine.stable_compound_rank`, `compounds.py`, their frozen benchmark, or language models.

## Scientific question and prior evidence

EXP018 demonstrates **correct** integer-exact accumulation of *previously rounded IEEE-754 score contributions* and stable top-k prefixes, but its source `compile_stable_compound_rank` repeatedly sorts entire k-sized state buckets whenever a new candidate is inserted. Also, a consumer evaluating multiple splitter **score penalties** has to rescan identical word lexical candidates and recompute `log1p(frequency)` for each policy.

H1: a **public versioned rerank** that accepts EXP018's already immutable `CompiledStableCompoundRanking.source_edges` and byte offsets can score multiple policies without another lexical scan or `log1p` call. Its outputs are **exactly equal to the frozen EXP018** for each independently configured scoring policy.

H2: a bounded **incremental sorted insertion** with a per-path comparison key assembled only once per candidate is faster than repeated bucket `list.sort` for ambiguity-heavy workloads, but small/sparse cases may regress. Preserve regressions and cold source compilation cost.

This does **not** make a better tokenizer, calibrate morphological meanings, improve natural Swedish spelling or replace the existing scorer. Correctness is tested against source-frozen reference behavior, not learned data.

## Public source-neutral API

New module `tokenizer_engine.policy_lattice_rerank`, opt-in standard-library-only:
- `CompoundScorePolicy` immutable parameters: `max_parts`, `split_penalty`, `linker_penalty`, `edit_penalty`, `whole_bonus`, `unknown_score` (same semantics, strict finite binary64 validation as `CompoundTokenizer`).
- `rerank_compiled_lexical_lattice(compiled, policy, *, max_k=16, max_updates=1_000_000)` uses **only** the public frozen lexical source edges, codepoint/byte offsets and score units; it must never invoke `CompoundTokenizer._edges`, tokenize a new dictionary, re-run `math.log1p` or modify the original `compiled` object.
- Returns the same immutable `CompiledStableCompoundRanking` type as EXP018 with `score_units`, ranked/analysis prefixes, exact source edge count and updated work count. Public derived ranking remains inspectable; consumer must explicitly hold and pass the source object (no global hidden caches).
- Scores are exact sums of the **stored rounded binary64 atomic contributions**. For states `(position,part_count)`, use `bisect` or equivalent bounded insertion on cached deterministic full path keys (score descending, fewer components, full path tuple), with a stable unique insertion index for exact ties; no repeated sorting of the entire bucket. Never silently drop a requested ranked candidate or exceed budget.

## Preregistered controls and fixture grid

- Reuse the exact synthetic source generator from merged EXP018: 3 arms `sparse_swedish_style`, `medium_ab`, `dense_ties`, **64 words each**, generator seed `18018`; no new gold text.
- Three frozen score policies:
  - P0: max_parts 8, split 2.0, linker 0.8, edit 0.5, whole bonus 1.5, unknown 0.0.
  - P1: max_parts 8, split 1.5, linker 1.2, edit 0.6, whole bonus 1.1, unknown 0.0.
  - P2: max_parts 8, split 3.0, linker 0.4, edit 1.0, whole bonus 1.5, unknown -1.0.
- **Primary correctness:** compare **all 576 arm×word×policy** full ranked `score_units`, paths/links/edits/status and UTF-8 roundtrips to a newly fresh `CompoundTokenizer` passed through frozen EXP018's `compile_stable_compound_rank`. Source graph must be byte-identical across policies; no reference oracle use at inference.
- Independent extra exhaustive toy path controls for 2–5 component words, ties, unknown fallback, linking `s` and final-e elision, Unicode, duplicate original source candidates. Reject malformed policy, model state, max k, overbudget requests and caller mutation. Verify `top_k(1,3,8,16)` are stable prefixes.
- A counting `CompoundTokenizer` subclass must show **exactly one `_edges` scan per original word**, zero after repeated reranking. Demonstrate snapshot immutability if original live lexical weights change.

## Controlled performance experiment (after correctness frozen)

Two CPU-affinity cores (two numeric threads), hash seed 0, no GPU or hosted Actions. For **each arm**, pre-build 64 original `CompiledStableCompoundRanking` snapshots for P0. Warm both implementations and compare:
1. Original exact scorer: reuse one prebuilt source `CompoundTokenizer` per policy, but `compile_stable_compound_rank` scans lexical edges and sorts buckets each time. **All three policies × 64 words**, source model construction *excluded*.
2. New versioned rerank: reuse the frozen 64 source graphs once; `rerank_compiled_lexical_lattice` three policies × 64 words, no source scan.
3. Separately time **initial source compilation of 64 words** and **k=1,3,8 cached readouts**. Never claim these one-time costs are free.

Use **9 interleaved pairs per arm** alternating which policy group runs first. Record every original nanosecond timing, source hash, fixture/policy SHA256, exact parity/work counts, first-use cost, medians, net-speed ratio and estimated break-even across independent policy batches; preserve negative results. If a batch exceeds source/time budget, mark it failed or unqualified without silently shrinking the dataset.

## Qualification & promotion rules

Freeze exact tested implementation/test/benchmark Git source before timing. Retain all failed/interrupted attempts, source SHA-256, full raw receipts, independent auditor and corruption tests. Test with two hash seeds and two CPU cores; full repo suite separately qualified. No model fits, BPE/Unigram/casual BPB, natural Swedish rights or model promotion. Preserve the still-blocked CoDeRooMor original acquisition (data-index #446, data-acquisition #562). The only valid speed claim is a measured **component rerank reuse** improvement; otherwise report an engineering capability with negative cost.

**IMPORTANT:** EXP018's original exact ranking code, frozen receipt and auditor remain immutable; this study introduces a separate versioned algorithm precisely so old evidence stays replayable.
