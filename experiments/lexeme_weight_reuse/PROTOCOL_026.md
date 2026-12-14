# EXP026 — Reuse immutable lexical log weights across compound analyses

**Frozen before benchmark execution.** Original baseline: `73fd300d64226094a8ff850f3235cc982336c2a8`; candidate branch: `perf/exp026-lexeme-log-reuse`. This is a task-neutral CPU component optimization of the existing standard-library-only `CompoundTokenizer`. No real Swedish publisher text, model fitting, causal LM inference or classifier claims.

## Hypothesis and exactness contract

In the EXP008 lexical DP, `math.log1p(entry.frequency)` is recomputed for each admitted partial-path extension even though a token lexeme's frequency is fixed for the lifetime of the tokenizer. Cache this *same binary64 value* exactly once per validated lexeme at tokenizer construction, share it across plain/linker/edit surfaces, and expose an immutable `lexeme_log_weights` mapping. Keep original DP state capacity, loop order, score addition/subtraction order, tie-breaking, unknown fallback, known-word collision and routing API unchanged.

**No rank difference is acceptable.** Compare every field in `analyze(top_k=1,3,8,16)` and `decide(top_k=1,3,8,16)` using `dataclasses.asdict` against the original `git show` implementation, including exact (not approximately equal) float scores, Unicode/UTF-8 offsets, status, alternatives and abstention.

## Frozen synthetic workloads

- `sparse_decide`: Swedish-inspired authored word constituents, simple two-part, linking `-s-`, final-e elision, out-of-vocabulary controls; call `decide(top_k=1)` which intentionally still runs an internal 16-beam.
- `dense_decide`: overlapping repeated-character lexemes with six allowed parts and many candidates; call `decide(top_k=3)` to measure the original 16-beam hot path.
- `unicode_analyze`: NFC-like accented and multibyte authored words, standard UTF-8/length fallbacks; call `analyze(top_k=16)`.
- `unknown_decide`: mostly absent word forms where no positive lexical path exists; retain as a control for cache overhead and unrelated work.
- `cold_construct`: identical authored 600-lexeme constructor calls; cost of precomputation must be reported, including potential regression.

The benchmark source builds a deterministic authored fixture and commits **no publisher text**. No workload is selected or altered after observing timed results.

## Procedure

- The runner obtains the **unaltered original** `compounds.py` from `git show <baseline_commit>:src/tokenizer_engine/compounds.py` on an exact GitHub checkout, and imports it as a separate module. Fail if unavailable. Both implementations use the same Python process, synthetic input words, weights and decoder-free operation.
- Exactly two permitted CPU cores, `PYTHONHASHSEED=0`, standard library only; nine paired baseline/new rounds per scenario, deterministic alternating order; warmup before measuring. The operation includes the complete source lexical DP and public decision for that scenario, but not tokenizer object construction unless explicitly the constructor scenario.
- Preserve all 90 raw timing samples (five scenarios × nine paired rounds × two implementations), source and authored-fixture hashes, cohort sizes, complete parity checks, and any negative results. Report medians and `baseline_median / candidate_median`; regard >1.05× as a noteworthy synthetic component win only with exact output parity. No pre-registered claim of universal speedup.
- Run new public API/mutation tests, relevant original unit tests and research inventory review on the exact checkout; commit verified receipt only after independent verification. Temporary hosted CI verification must be removed before merge.

## Interpretation boundaries

The optimization does not reduce required lexical candidate exploration or replace an actual SentencePiece codec. `decide(top_k=1)` currently calls `analyze(top_k=16)`, so avoid attributing EXP025 performance to a narrower internal beam. Construction overhead and no-match regressions are real costs. Preserve historical EXP025 and WSD006 work unchanged.
