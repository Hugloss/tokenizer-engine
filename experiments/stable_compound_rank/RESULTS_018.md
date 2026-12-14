# EXP018 — Exact-dyadic compound ranking and candidate-lattice reuse

**Status: completed and independently audited component-correctness study, no model promotion.** The protocol was frozen at commit `edc9b6c74cf406e0edb1eb47eadb1ed5002d5912` before implementation. The exact implementation, benchmark and correctness tests were frozen **before any timed run** at `3dae02fed68d59818138afd56a2fc2efe9f6a8b0`. The two initial run attempts were interrupted by the execution-tool limit *before producing completed receipts*; neither is counted as a benchmark. The later uninterrupted frozen-source run completed all three preregistered arms and nine paired rounds each.

## What was implemented

New optional, public, standard-library-only `tokenizer_engine.stable_compound_rank`:
- `score_float_units(value)` preserves a **finite existing binary64 value** exactly as an integer in units of `2^-1074`; its signed integer summation is associative and order-independent. **Atomic `math.log1p` outputs are still binary64 approximations**; this is not exact real mathematical log ranking or calibrated word probability.
- `compile_stable_compound_rank(splitter, word, max_k=16, ...)` captures **all** reversible source lexical edges once, exposes public original Unicode/codepoint and UTF-8 byte offsets, component forms, lexemes, linking/edit features and numeric score units. Bounded exact-integer additive DP returns one immutable `CompiledStableCompoundRanking`, no hidden global cache.
- `compiled.ranked_top_k(k)` / `analysis_top_k(k)` read prefixes of the **same frozen ranking**, without rescanning the original lexicon. Caller explicitly holds the ranking and can inspect original input/edges.
- The original `CompoundTokenizer.analyze`, `decide`, `compound_snapshot`, previous experiment inputs and historical receipts were **not modified or replaced**. The versioned API uses different **exact-sum-of-rounded-floats** scoring semantics by design.

## Verified algorithmic result

**16/16 original focused controls PASS**, including 128 fictional words independently exhaustively enumerated by a `fractions.Fraction` path oracle. On the existing repeat-`a` 44-codepoint counterexample, the old finite-beam floating scorer's top-1 and top-16 best segmentation **disagree**. The new version's own ranked output is a consistent prefix for every `k=1..16`, and independently recompiling at those widths yields the same prefix on that counterexample.

The tests also independently check exact signed subnormal/almost-overflow binary64 representation, root/import shape, duplicate candidate surfaces, linking `-s-`, final-`e` deletion, Unicode `å ä ö`, emoji, NUL, malformed scalar values, unknown fallback, insufficient budgets, no hidden rescans, immutable public outputs and byte-perfect reconstruction. **This establishes deterministic score arithmetic for the frozen toy cases, not a proof of natural Swedish segmentation correctness.**

## Controlled 9-pair timing experiment

Exactly **2 CPU-affinity cores `[0,1]`**, Python **3.13.5**, `PYTHONHASHSEED=0`, 3 fictional source-vocabulary arms × 64 words and 9 interleaved old/new rounds. Each pair includes a work-count checksum and the original nanosecond observations. No models were fitted and no publisher-source bytes acquired. The experiment is a timing comparison on **two different numerical score semantics**, not a fair accuracy benchmark.

| Frozen workload | Lexicon entries | Old float analyzer / 64 | New exact-rank compiler / 64 | Relative new speed | Cached k=1,3,8 slices / 64 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `sparse_swedish_style` | 8 | **1.322625 ms** | 1.923206 ms | **0.688× — regression** | 0.024037 ms |
| `medium_ab` | 13 | **31.658339 ms** | 32.721391 ms | **0.968× — regression** | 0.050647 ms |
| `dense_ties` | 4 ambiguous pieces | 1848.248265 ms | **1807.005082 ms** | **1.023× small gain** | 0.078909 ms |

*All timings are per 64 word batch. Cached-slice medians exclude initial compilation and cannot be interpreted as end-to-end reranking speedups. No peak-memory benchmark was controlled.* The compilation result was frozen before the top-k slicing measurement, so the latter demonstrates cheap **reuse of already derived information**, not free inference.

**Negative evidence:** Exact integer-score ranking costs ~45% more runtime on the sparse arm and ~3.36% more on medium ambiguity. The dense ~2.28% speed gain is modest and cannot justify unconditional replacement of the existing analyzer. Keep old behavior as the default. Old/new return the same number of paths in all three fixtures but can rank their labels differently; equal paths does not mean exact semantic equality.

## Archived original evidence and independent audit

- Full original receipt: **8,212 bytes**, SHA-256 `f5bed918f47a46d787504bd092f592fc2e230335093c75958cba32cecef6abf1`.
- [Lossless XZ receipt](receipt_018.json.xz): **1,904 bytes**, SHA-256 `c3949e4214546d309aa3c07e262cc7e15aa3fc991ba996bd3695ab5575e19ccc`, Git blob `551536ad2afeecd138bbc0243790865f43ea4e5a`.
- [Independent no-timing audit](audit.py) checks raw and compressed digest, five exact source files/sha256, original fixture/lexicon digests, all 192 compiled ranked-word sets, **27 individual paired timing hashes**, numerical median arithmetic and explicit negative outcomes.
- [Seven receipt-corruption controls](test_audit.py) reject altered nonmedian timings, claim falsification, source substitution, wrong environment, bad order and missing arms.
- **27/27 focused tests PASS under each `PYTHONHASHSEED=0` and `123`**, two cores `0,1`, no skips or errors. No hosted Actions, no full repository suite, no real-data fit or causal LM benchmark.
- The source matching was checked against exact upstream GitHub blobs for `compounds.py` / `utf8.py` and against the submitted GitHub blobs for all newly added experiment sources. The full GitHub repository was **not locally cloned**; this is focused exact-source snapshot qualification, not a full clean-checkout release attestation.

To reproduce from a **complete checkout**:

```bash
PYTHONPATH=src:experiments/stable_compound_rank PYTHONHASHSEED=0 \
  taskset -c 0,1 python -m unittest discover \
  -s experiments/stable_compound_rank -p 'test_*.py' -v

PYTHONPATH=src:experiments/stable_compound_rank PYTHONHASHSEED=0 \
  taskset -c 0,1 python experiments/stable_compound_rank/audit.py

# New output only; do not overwrite original frozen evidence:
PYTHONPATH=src:experiments/stable_compound_rank PYTHONHASHSEED=0 \
  taskset -c 0,1 python experiments/stable_compound_rank/benchmark.py \
  --source-commit 3dae02fed68d59818138afd56a2fc2efe9f6a8b0 \
  --output /tmp/exp018-new-receipt.json
```

## Interpretation and next gate

**Established:** numerically stable exact **summation of binary64 contributions** with independently checked small-lattice ranking and public, immutable source-lattice/top-k reuse.

**Not established:** true real-logarithm optimum, natural-language ambiguity resolution, real Swedish morphology, BPE/Unigram improvements, causal next-byte bits-per-byte, memory footprint or any production speedup. CoDeRooMor original acquisition/rights remain blocked at `data-index #446` and `data-acquisition #562`. Future optimization could cache more path-comparison keys or use a bounded heap to avoid repeated full sorting, but it requires its **own frozen protocol and negative controls**, not rewriting the original experiment.
