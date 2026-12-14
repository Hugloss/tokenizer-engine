# EXP028 — One lexical scan, adaptive exact compound-ranking DP

**Predeclared 2026-12-14 before EXP028 implementation/timings.** Baseline merged `main`: `5df0f587ec788fb1938d765484b76a477e30e608`; EXP027 isolated public comparator `BoundedCompoundTokenizer`. Separate from ongoing WSD007 PR #44; do not touch prior tests, raw receipts, publisher data, or default `CompoundTokenizer`.

## Hypothesis

EXP027's bounded-key beam gives 6.072× synthetic dense lexical ranking but incurs 3–6% regressions for simpler words. A new **explicitly selected** `AdaptiveCompoundTokenizer` should choose between the *original* append/sort beam and the opt-in bounded-key beam using only the already enumerated outgoing lexical graph for the word. Do **not** pre-scan and then call either existing `analyze` (which would scan every source position again), and do **not** cache words globally. Expose a reusable, immutable public `AdaptiveAnalysisEvidence` containing the word's analyses, chosen strategy, exact count of enumerated source edges, scanned positions and frozen admission threshold. A call to `analyze_with_evidence` must perform exactly **one _edges(word,pos) call per input codepoint**; `analyze` delegates to this without rescanning. Inherited `decide` must retain the exact historical 16-candidate collision abstention.

## Frozen algorithm choice (not tuned from results)

Count outgoing source edges **during the same list build that existing analyzers perform**. Select `bounded` iff all conditions hold:
- `top_k >= 4`,
- `max_parts >= 3`,
- `source_edge_count >= max(24, 2 * len(word))`.

Else choose `original`. The candidate never reads an input file, calls tokenizer lexicon source twice or builds any global cache. Branch **once before DP loops** to avoid per-path strategy checks. Preserve exactly the baseline `_key`, lexical score arithmetic/order (including `math.log1p`), final sorting, known-word ambiguity, unknown fallback, Unicode UTF-8 bytes, resource/error limits, type handling and public `CompoundAnalysis`/`CompoundDecision` shapes. Source evidence consists of the identical already scanned outgoing graph, not reconstructed predictions.

## Frozen measurements and controls

Reuse EXP026/027 `experiments/lexeme_weight_reuse/benchmark.py:scenarios()` **unchanged** (fixture SHA-256 `7889e5e78032c8f28c21a4e8cdc50f50707eb94544641cde44c3830f7e21c5e8`) for sparse `decide(k1)`, dense `decide(k3)` (internal k16), Unicode `analyze(k16)`, unknown `decide(k1)` and cold constructor. The adaptive third arm must use exactly this data. No performance decisions conditioned on test results.

Benchmark three real public implementations on one exact checkout: baseline default `CompoundTokenizer`, merged EXP027 `BoundedCompoundTokenizer`, and proposed `AdaptiveCompoundTokenizer`. Default/bounded source SHA256 fixed by commit `5df0f587`; confirm they remain unchanged. For all distinct frozen words, check dataclass-exact `analyze` and `decide` at k=1,3,8,16 against **both reference implementations** (1,096 × 2 complete comparisons). Add independently authored threshold-crossing and randomized Unicode/ambiguous tie tests, plus one-trie-scan instrumentation, no-cache leakage and immutability tests.

Benchmark: Python 3.11, `PYTHONHASHSEED=0`, exactly two Linux affinity cores; nine alternating/rotated 3-arm rounds per frozen scenario, 5 workloads ×9×3 = 135 original individual timing samples, with 45 complete triplets and raw per-arm ns. Warmup symmetrically; same internal workload repetition counts as EXP027 (dense 4, cold 4, other 10). Compare medians: `original/adaptive`, `bounded/adaptive` and original/bounded. A provisional **mixed-workload** success requires all public outputs equal, dense adaptive >= 1.05× faster than original, dense adaptive >= 0.90× speed of bounded (i.e. `bounded_median/adaptive_median >= 0.90`), and each of sparse, Unicode and unknown >=0.97× of original, with cold >=0.97×. If guard fails, do not claim a universal win or auto-enable; preserve negative controls and either leave opt-in or revert hypothesis with findings documented. No promotion of default even on success without real-world validation.

Independently audit pinned Git source hashes, fixture hash, all 135 original timings, exact parity accounting, threshold identity and success/failure against guard. Preserve *all* failed/interrupted attempts and negative results. Verify standard-library root import, existing compound/routing tests, public API and all receipts under hash seeds 0 and 123, with at most a short temporary GitHub Actions workflow removed before merge.

## Interpretation

This is synthetic Python lexical **component** optimization only. It does not improve trained token quality, tokens per byte, causal loss, real Swedish segmentation, WSD, classification accuracy or vLLM throughput. Public derived evidence is explicit; no downstream consumer should need a second scan just to inspect the strategy and lexical source costs.
