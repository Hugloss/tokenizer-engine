# EXP013 — exact finite-state byte likelihood via reusable dynamic programming

**Completed 2026-12-14.** Experimental mathematics and component performance only. Preregistered at [PROTOCOL_013.md](PROTOCOL_013.md), commit **535f6bc589718d8327b32a9af9bde22a08222e07**, before evaluation. Executable benchmark source frozen before timing at **355c9790d04e7124d6aa482ea16a2e4950ea18b6**.

## A bounded-state probability optimization, not a transformer shortcut

The decoded byte string can have many valid token-ID paths. EXP011 computed their exact total likelihood by exhaustive enumeration. This study assumes a **finite-state** autoregressive next-token model whose conditional distribution depends only on one of two explicit states. It compiles byte matches once per target and model distributions/transitions once per declared state, then uses a forward log-sum-exp DP over byte-position × finite-state cells. The resulting exact probability **includes EOS** and agrees with the independently frozen exhaustive reference. These assumptions are not verified for general transformers.

### Frozen fictional benchmark and controls

Vocabulary: IDs 1 → byte “a” and 2 → bytes “aa”, distinct EOS -1. Model state set {0,1} with frozen state-specific normalized probabilities and deterministic transitions; target is **22 repetitions of the ASCII byte a**.

| Exact quantity | Result |
| --- | ---: |
| Valid tokenization paths of 22-byte target | **28,657** |
| Reusable byte-match lattice edges | **43** |
| Distinct reachable byte-position/state cells | **44** |
| Evaluated state edges | **82** |
| Exact decoded-byte BPB | **0.3092812165** |
| Exact decoded-string natural log probability | **−4.7163028712** |
| DP versus independent exhaustive original probability | **Equal within 1e-12 absolute log probability** |
| Additional 256-byte run | Exact forward probability finite; path count >10^40 |

The reusable **compile_byte_lattice**, **compile_state_model**, and **score_bytes_forward** functions are public, importable *experimental* APIs. They expose immutable token-edge arrays, per-state normalized log probability arrays, state transition arrays and operation counts rather than concealing derived data in a model callback. Nonempty byte pieces guarantee a directed acyclic position graph. Duplicate token IDs with the same bytes are treated as distinct token paths. All raw byte offsets use the existing lossless tokenizer-engine UTF-8 codec.

### Measured component operation times

Nine **interleaved paired** timings (two physical CPU-affinity cores [0,1], Python 3.13.5), with each method warmed up once before collection, all returned the same exact byte likelihood:

| Method | Median runtime (ms) | Median paired baseline-to-method ratio |
| --- | ---: | ---: |
| Independent EXP011 exhaustive enumeration | **193.436** | 1× |
| Finite-state DP incl. compiling lattice/model each call | **0.085323** | **2,263.12×** |
| Finite-state DP with precompiled reusable lattice/model | **0.045115** | **4,279.99×** |

The complete nine timing pairs, min/max times and min/max per-pair speedup ratios are retained in the original receipt. **This measured speedup is strictly for the given Python finite-state component versus the EXP011 recursive exhaustive implementation.** The reference model recalculates token-prefix state when enumerating paths, so the ratios combine algorithmic path-count reduction with avoided redundant callback work. They must not be extrapolated to optimized native libraries, arbitrary vocabularies, real text, general transformer inference, token counts, or language-model quality.

### Verification and source integrity

- 17 independent small exact-oracle/Unicode/duplicate-byte/finite-state/resource-validation tests and 6 original-receipt integrity/corruption tests: **23/23 focused tests PASSED twice**, zero skips/failures/errors with Python hash seeds 0 and 123, exactly two CPU cores.
- Independent [auditor](audit.py) bounds XZ decompression, authenticates evaluated-source SHA-256s and original receipt, recomputes DP and original exhaustive probability without timing, verifies all nine timing-pair arithmetic and checks 28,657 path / 43 lattice-edge / 82 reachable-edge counts. Both local audit replays passed.
- Original full **5,483-byte JSON** receipt (SHA-256 **a1334b435febe158ea05718057736cb0fce46c8b7947498177abe1d1ce5f5d2a**) preserved losslessly as [receipt_013.json.xz](receipt_013.json.xz), **1,560 bytes**, compressed SHA-256 **5b6d98d2c9fb3e2047bed7b286a54f873ada38acc92bb3128bba4b06c3ae3d09**.
- Exact evaluated SHA-256s: forward.py **ad2db03ece39ab97260968e4aa6dd0ebff6e412f80329c842747dab8631e00b5**, benchmark.py **b017b92f6ad201cd52856ab8fbfc667ede9667df442f5aba116a4cd7b32ab22f**, prior frozen EXP011 accounting.py **4801a9002a4ca2bf7f11b1bce35f0395aa4ad6517ec76bc1f22cc9521459f555**, existing tokenizer-engine utf8.py **1a6dab8567c479bb258a34342cbb21b997362ea33452c871351cfdf9727d9cf8**. Full exact identities and commands are in [VERIFICATION_013.json](VERIFICATION_013.json).
- No hosted GitHub Actions, no trained model or source acquisition; the entire repository suite was **not run**.

## Negative limits and non-promotion

Finite-state sufficiency is a **strong modelling assumption**, not a feature of all causal language models. Arbitrary transformers can have prefix-dependent hidden states that cannot be merged merely because their last few token IDs match. Restrict resource limits and reject invalid transition probabilities or oversized byte-position/state matrices; no silent approximation is permitted.

Previously merged [PR #9](https://github.com/Hugloss/tokenizer-engine/pull/9) and [PR #11](https://github.com/Hugloss/tokenizer-engine/pull/11) found that synthetic compound-marking and marker-free component-only training generally **increased BPE/Unigram token fertility** relative to whole-word training. EXP013 does not reverse those negative results; it proves a special-purpose *exact likelihood computation optimization*, not a better tokenizer.

Original real Swedish source rights/bytes are still blocked by [data-index #446](https://github.com/Hugloss/data-index/issues/446) and [data-acquisition #562](https://github.com/Hugloss/data-acquisition/issues/562). No generative causal BPB on trained models, test-set improvement, production memory optimization or production model promotion is claimed.

**Outcome:** an auditable, reusable mathematical lattice and finite-state DP with very large controlled component speedups; boundaries preserved, negative evidence retained, zero model-quality claims.
