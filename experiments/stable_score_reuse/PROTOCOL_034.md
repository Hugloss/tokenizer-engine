# EXP034 — Reuse exact atomic-score computations inside a compiled compound ranking

## Status and source freeze
Preregistered on 2026-12-14, anchored to GitHub `main` at `ee3421541eb4fda709b70e2ee1e0618e19171e8c`. This protocol is committed **before** the new implementation or timed benchmark. Earlier exploratory isolated Python frequency-scoring timings are **not** counted as a preregistered experiment.

## Question
The EXP018 exact ranker currently computes `score_float_units(math.log1p(entry.frequency))` once **per source edge**. The same positive, finite frequency may occur across many surface forms, linking variants, and word positions. Because that atomic conversion depends only on the numerical frequency, can caller-opted-in **per-compilation frequency reuse** reduce this repeated work without changing a single ranked choice?

## Frozen implementation contract
- Add `reuse_atomic_scores: bool = False` to `compile_stable_compound_rank`, preserving the historical opt-in exact-ranker default.
- In the enabled mode, cache `float -> exact dyadic units` in a dictionary owned by **this compilation only**. Validate each source entry before cache lookup. Use actual `entry.frequency` (not lexeme or substring identity), ensuring independently supplied homonyms and linking forms with equal frequencies share only a mathematical operation.
- No global or tokenizer-level cache; no mutated source lexicon. Retain all source edges, their immutable original offsets/metadata, and exactly the same per-edge atomic units.
- Publish `atomic_score_evaluations` as an immutable result counter so other consumers can inspect how often the expensive conversion actually ran. Existing `source_edge_count` and `examined_updates` remain unchanged.
- Do not change legacy `CompoundTokenizer`, old receipts, known-word protection, WSD, runtime streaming, or other ongoing PR work.
- Reject non-boolean reuse flags rather than silently accepting truthy objects.

## Preregistered controls
1. Exact full `ranked` / `analysis_top_k` / `source_edges` / `byte_offsets` parity with reuse disabled, including stable exact score units, status, tie ordering and Unicode/UTF-8 offsets.
2. One source `_edges` request for each codepoint position in **both** variants. No hidden second scan.
3. `atomic_score_evaluations == source_edge_count` with flag off, and `== distinct validated positive frequency count` with flag on.
4. Unknown, empty, ambiguous repeated-character, linked `-s-`, elided-final-e and non-ASCII inputs. Invalid frequencies, budgets, max-k and flags must reject without false success.
5. Frozen 64-word synthetic cohorts, seed 34034: (a) sparse lexicon and mixed known/unknown strings, (b) dense repeated 2- and 3-character component weights, (c) predominantly distinct frequencies. The distinct-frequency arm is a required **negative control** for cache overhead. Fixture design and benchmarking script must be committed before timing.

## Timing plan and decision rule
- Nine **alternating paired** full-compiler timings for each cohort: old/default mode versus identical exact arithmetic with per-compilation reuse; same source tokenizer, same words, warmed once before measured pairs.
- Exactly two CPU affinity cores (prefer [0,1] if available); Python version, hash seed, fixture SHA-256, source commit, all raw nanosecond observations and one checksum per pair recorded.
- Report median old/new and speedup as old/new; keep every completed negative outcome. Report cold end-to-end compile times separately from any inner-loop scorer microbenchmark. This experiment is *not* Swedish word-sense accuracy or language-model throughput.
- If the unique-frequency control regresses, leave the optimization **opt-in**. Do not select or change default based on a single favorable synthetic arm.
- Run focused controls at `PYTHONHASHSEED=0` and `123`, record exact source checkout qualification (or limitations), no skips misrepresented as pass.

## Concurrent-work isolation
PRs #49 (context sets / EXP032) and #50 (streaming batches / EXP033) touch separate modules. This experiment exclusively owns `src/tokenizer_engine/stable_compound_rank.py`, its new focused tests, documentation and `experiments/stable_score_reuse`. Rebase only after checking the live PR file lists.
