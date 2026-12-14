# EXP020 — Reusing exact compound lexical evidence across score policies

**Completed 2026-12-14; component-level synthetic optimization only.** This does **not** establish a better tokenizer, real-Swedish word understanding, causal language-model bits per byte or production inference speedup. It adds a versioned opt-in reranker, not a change to the original EXP018 scorer, its code, benchmark or receipt.

## Provenance and frozen design

- Pre-implementation [PROTOCOL_020.md](PROTOCOL_020.md) committed at `3531df3f454453fd882ed37a14bd7ce92b54b98f`, before comparisons or training.
- Original implementation and benchmark sources frozen **before timing** at commit `eeac65f30447f782dae79d24de82d0989d68d584`. No source code or fixture edits were made afterward.
- The generator and source scorer are imported directly from frozen EXP018 `experiments/stable_compound_rank/`, without modifying their code/receipts. Three authored fictional arms (`sparse_swedish_style`, `medium_ab`, `dense_ties`) contain 64 words each. Three predetermined score policies alter part/split/linker/edit/whole penalties.
- **576/576 complete arm × word × policy ranked results match EXP018** exactly, including all score units, order, original word/byte offsets, linker/edit metadata and DP update counts. An independent exhaustive Fraction oracle checks 744 short fictional word-policy cases. This tests algorithmic equivalence, not correct language interpretation.
- All source texts and lexical weights are artificial, not publisher datasets. Exactly two CPU affinity cores `[0,1]`, Python 3.13.5, `PYTHONHASHSEED=0`, 9 interleaved timing pairs per arm and no model fits, GPUs or hosted Actions.

## Public reusable implementation

`tokenizer_engine.policy_lattice_rerank` exports:
- `CompoundScorePolicy` — immutable explicitly validated binary64 score policy, also constructible from an existing `CompoundTokenizer`.
- `rerank_compiled_lexical_lattice(source, policy, max_k=16)` — explicitly reuses a complete, immutable `CompiledStableCompoundRanking.source_edges` and byte offsets. Does not call the source `_edges` lexical scan or `math.log1p` again, and stores each candidate comparison key once for bounded binary insertion rather than repeatedly sorting an entire state bucket.
- Returns the same public immutable rank type and exact integer-dyadic binary64 sum semantics as EXP018, including inspectable candidate lattice, DP work counts and stable top-k prefixes; resource budgets fail closed.

The external caller must build and retain the original lattice once, then may reuse it under several score policies. **No persistent process-global cache** or automatic replacement of existing compound routing occurs. The original source result and historic snapshots are untouched.

## Actual paired component benchmark

Each entry is the **median elapsed time for 192 word-policy rankings** (64 words × 3 policies), over nine alternating baseline/new timing pairs. The separate one-time source-lattice compilation cost covers 64 words. This study compares exact ranking variants, not learned tokenization quality.

| Synthetic workload | Fresh EXP018 exact compilation / 192 | Reused lattice reranking / 192 | **Steady-state speedup** | Source build once / 64 | First three-policy use, including source | **Cold-start speedup** |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Sparse Swedish-like | 5.954501 ms | 3.652367 ms | **1.6303×** | 2.587290 ms | 6.239657 ms | **0.9543× (regression)** |
| Medium ambiguity | 101.658417 ms | 31.409185 ms | **3.2366×** | 39.567890 ms | 70.977075 ms | **1.4323×** |
| Dense ambiguity | 5496.152788 ms | 545.277400 ms | **10.0796×** | 1838.136963 ms | 2383.414363 ms | **2.3060×** |

**Negative result preserved:** For the sparse fixture, first-use ranking is **4.57% slower** when initial source compilation is counted. Its estimated break-even is two three-policy batches, not a separately measured two-batch experiment. This is precisely why all consumers must not be forced onto this implementation. For medium/dense fixtures the estimated break-even is one three-policy batch.

The dense **10.08×** gain is for *repeated exact reranking after compilation* on artificial dense ties. Some benefit derives from avoiding repeated `_edges` scans, and some from bounded insertion instead of full state-bucket sorting; **the benchmark does not isolate those mechanisms individually**. This speedup must not be extrapolated to natural-language tokenizers, BPE/Unigram, transformer inference, or arbitrary memory budgets. Peak memory was not controlled.

The source is immutable, caller-owned, and inspected independently; no new language-model quality claim follows from the numerical speedup.

## Frozen original receipt, audit and controls

- Original raw JSON receipt: **10,346 bytes**, SHA-256 `e57ffb71a496ec584fdce40e75fcb909a296c09b295005c9c1098bbd3ac1f96b`.
- Lossless compressed [receipt_020.json.xz](receipt_020.json.xz): **2,276 bytes**, SHA-256 `3a75043cffdc5c89b1de1ca41884cbf8ecfb4bb031a9e9727c2059d4e933f651`, Git blob `719a1e4d600dd1d5a7ae22f88b5e454ae241f37d`.
- All **27 raw paired timing observations**, their ordering, first-use compilation nanoseconds, source checksums, exact per-policy output digests and complete path/work counts are preserved. No completed observation was discarded.
- [Independent no-training auditor](audit.py) regenerates all 576 source rankings, compares them with the original exact implementation, verifies nine SHA-256 source files, original compressed/raw receipt hashes, **every** timing/cold-build observation via pinned per-arm digests, and recomputes median/break-even arithmetic. [Eight forgery controls](test_audit.py) reject nonmedian changes, cold-build substitutions, false speedups, source and policy substitutions, missing arms, altered run order and unsupported model claims.
- The auditor originally contained five **provisional** source-hash values from an earlier working snapshot; this caused its first local audit replay to fail. The values were corrected to the byte-verified hashes recorded by the frozen original benchmark. **The benchmark, raw observations and source files were not edited.** The next exact-replay audit passed.
- Final local **23/23 focused tests passed twice**, under hash seeds `0` and `123`, exactly two CPU cores, zero failures, errors or skips. This includes 11 opt-in API controls, four frozen benchmark/exhaustive reference tests and eight independent receipt/corruption tests. Original files were compared to exact GitHub blob identities, but the complete GitHub repository was **not locally cloned**; full repository tests remain outstanding.
- Original two-core commands and source hashes are in [VERIFICATION_020.json](VERIFICATION_020.json).

Reproduce from a complete checkout (each output must be new; never overwrite frozen evidence):

```bash
PYTHONPATH=src:experiments/policy_lattice_reuse:experiments/stable_compound_rank \
 PYTHONHASHSEED=0 taskset -c 0,1 python -m unittest discover \
 -s experiments/policy_lattice_reuse -p 'test_*.py' -v

PYTHONPATH=src:experiments/policy_lattice_reuse:experiments/stable_compound_rank \
 PYTHONHASHSEED=0 taskset -c 0,1 python experiments/policy_lattice_reuse/audit.py

# Expensive synthetic replay; requires two cores; NEW output only
PYTHONPATH=src:experiments/policy_lattice_reuse:experiments/stable_compound_rank \
 PYTHONHASHSEED=0 taskset -c 0,1 python experiments/policy_lattice_reuse/benchmark.py \
 --source-commit eeac65f30447f782dae79d24de82d0989d68d584 \
 --output /tmp/exp020-new-receipt.json
```

**Conclusion:** Explicitly expose and reuse expensive lexical source edges and score atoms; cold-start measurement, strict score parity, deterministic source/byte boundaries and negative findings are mandatory. No tokenizer model is promoted. The real Swedish CoDeRooMor dataset/rights remain unqualified at data-index issue #446 and data-acquisition issue #562.
