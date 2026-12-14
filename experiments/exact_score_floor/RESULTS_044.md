# EXP044 — Score-floor early rejection FAILED the frozen incremental gate

**Final result: negative synthetic experiment, no production implementation
promotion.** [Original frozen protocol](PROTOCOL_044.md) was committed at
`2886781fde7e03f7e7d9cf7b2d027bc9187521d2` before any implementation
or timing, based on previously merged EXP039 main
`097ca7856533c21cea8c7e57103ce41817e643a5`.

The exact measured experimental source commit was
`b1c3f8d5cedc30a5e897e0235e835a04751c29bf`.
[Original successful two-core workflow #49384143887](https://github.com/Hugloss/tokenizer-engine/actions/runs/49384143887)
qualified original tests and **all 27 original paired observations**.
The candidate production-source change was then **reverted byte-for-byte**
because the prespecified incremental dense acceptance requirement **>=1.05×**
was not reached. Original experimental implementation and exact test source
are separately archived under [archive/](archive/), with original Git
blob hashes verified by [audit.py](audit.py). The archived
[benchmark.py](benchmark.py) is a frozen historical runner for the
original checkout, **not runnable against restored main without
checking out its original source commit**.

## What was measured

EXP039's existing, already-opt-in `"ordered"` ranker versus a stricter
`"ordered_score_floor"` candidate. The candidate rejects an exact
lower-score path if the original destination per-state beam is full,
**after** updating/checking the original expansion budget, but **before**
allocating the candidate path and full tie comparison. Equal score ties
remain fully ranked. It does not derive Swedish lexical meaning.

The original complete dataclass and byte-offset results were identical
on all three frozen 64-word synthetic arms and two arithmetic modes.
Tests passed **9/9 with hash seed 0, 9/9 with seed 123**,
the unchanged EXP039 controls **8/8**, EXP018 mathematical controls
**16/16**, and EXP034 atomic-reuse controls **7/7**.

## Controlled incremental results — all original observations retained

**Python 3.11.18, 2 CPU affinity cores [0,1], PYTHONHASHSEED=0.**
Nine alternating full-compiler timing pairs per arm after warmup, no
outlier deletion. Original [receipt_044.json](receipt_044.json) stores
all 27 raw pairs with individual SHA-256, source identities and exact
work counts; the full archived receipt SHA-256 is
`3393c30d8be7651fa524a276b34f9e2ddb7df01c22beac278492bde5211151d4`.

| Frozen workload / 64 words | EXP039 ordered median | EXP044 score-floor median | Incremental old/new |
|---|---:|---:|---:|
| Sparse mixed | 1.920845 ms | **1.916695 ms** | 1.0022× |
| Dense repeated | 202.548064 ms | **196.690120 ms** | **1.0298× — FAIL** |
| Distinct frequencies | **6.234160 ms** | 6.293643 ms | **0.9905× regression** |

The representative dense word's untimed original comparison-key count
fell **970→849 (−12.47%)**, but the end-to-end cold ranking improvement
was only 2.98%, below the precommitted 5% threshold. Dense source edges
**4,724**, DP expansions **80,559** and atomic conversions **4,724**
are identical between compared modes. This demonstrates that little
additional end-to-end benefit remains from the strict score-only cutoff
after EXP039's larger optimization.

## Decision and negative evidence

**No API promoted.** Production
`src/tokenizer_engine/stable_compound_rank.py` was restored to the exact
EXP039 merged Git blob `86a05d9db92c28f72b9bdc442fdf3c1895f794aa`.
The original source experiment remains reproducible by checking out
`b1c3f8d5cedc30a5e897e0235e835a04751c29bf` and running the originally frozen code, not by
silently changing the default or the original receipt.

The original `"reference"` and opt-in `"ordered"` modes remain the only
supported choices. The two measured negative controls and all completed
timing pairs remain archived. This experiment provides **no evidence**
about new tokenizer training, real Swedish sense correctness, causal
language-model loss, token-count efficiency, memory, or vLLM throughput.
