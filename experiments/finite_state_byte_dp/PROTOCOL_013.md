# EXP013 — exact decoded-byte likelihood through reusable finite-state dynamic programming

**Preregistered 2026-12-14 before EXP013 implementation benchmarks**, based on merged tokenizer-engine main `bbee932889c05d90792d1634333c4b5bbc61fb83`. This study extends the independently merged [causal-byte-accounting EXP011 PR #10](https://github.com/Hugloss/tokenizer-engine/pull/10) without touching its frozen source/receipts. EXP012 is currently claimed by concurrent PRs #12 and #13; EXP013 is the new study ID.

## Goal and mathematical scope

The exact byte-string likelihood is a sum over all token-ID paths decoding to the same target bytes, *including EOS*. EXP011 enumerates every path, which can grow exponentially with target length. When a causal next-token distribution depends **only on a bounded deterministic state**, the total mass can instead be computed by forward dynamic programming on the directed acyclic product of **byte position × state**. This assumption fits a finite-state Markov language model, not an arbitrary transformer whose hidden state can encode the entire token history.

Preregistered hypotheses:
- **H1 (equivalence):** The forward log-sum-exp DP returns the same exact decoded-byte probability (including EOS) as the independent brute-force exhaustive EXP011 reference on every eligible tiny example. Duplicate byte surface with different token IDs must be separately counted.
- **H2 (reuse):** Materialize a reusable immutable byte-match lattice, including token edges and target-byte provenance, once per target and vocabulary; share across finite-state models. Materialize validated normalized per-state next-token log probability maps once per unique state and expose them for downstream auditing. This reduces repeated derived information without changing the model.
- **H3 (efficiency):** On fixed authored input `"a" * 22` and vocabulary tokens `a` and `aa`, there are **28,657** complete tokenization paths; 2-state conditional distributions do not change path count. Compare independent exhaustive enumeration and DP on exactly two CPU cores using **9 interleaved paired wall-clock samples**; report median times, per-pair ratio, min/max and actual operation counts. Record any failure, negative result or inconsistent timing; never claim general transformer speedup.
- **H4 (boundaries):** A model with unbounded token history cannot be reduced to the finite-state DP without proving the sufficient-state condition. An unknown/missing state, non-stochastic distribution, invalid transition or too many byte/transition cells must fail explicitly. No corpus or trained neural model.

## Frozen toy fixtures and controls

- Vocabulary: `{1: b"a", 2: b"aa"}`, distinct EOS ID -1. Model state set {0,1}; conditional distributions change with state, each summing exactly to one. Token transition swaps state when a two-byte piece emits; one-byte piece retains state. Initial state=0.
- H1: exhaustive small targets of length 0 through 10, plus strings `ab`, Unicode `å` and NUL/emoji with byte-fragment vocabulary controls. Check probability mass, log probability, token counts and prefix-specific state transitions. Pure state-independent uniform case must agree with exact closed-form Fibonacci path counts, including EOS.
- H3: benchmark length **22** exact `"a"*22`, **9 paired measurements** after one warm-up, alternate DP/DFS order in successive pairs, two-core affinity [0,1]. Report raw pairs and median ratio; single-process timing is a **component operation** benchmark only. No high-level LM training/inference throughput claim.
- Count all admissible tokenizations via DP in integers as a cross-check, even where exhaustive enumeration is refused due budget; do not silently claim a path count on a path-capped run.
- Reject zero-length pieces, invalid Unicode scalars, unknown tokenizer IDs, invalid/NaN/infinite/non-normalized probabilities, transition outside declared finite state set, missing EOS and excessive resource limits.
- A very long target with many valid tokenizations (>EXP011's 10k path budget) must return the exact bounded-state DP result rather than truncating, unless its own explicit configured byte/state/edge budget is exceeded.

## API ownership and evidence

Research implementation belongs in `experiments/finite_state_byte_dp/` as a reusable importable experimental helper; do not promote as a general production tokenizer without follow-up validation. Reuse the merged `tokenizer_engine.utf8.encode_utf8` codec to preserve exact UTF-8 bytes and the immutable EXP011 reference code for independent tiny-test comparison; do not mutate old receipts. No private source, publisher corpus, transformer weights, new network download or CI-heavy training.

Freeze executable source commit and hashes **before any timed benchmark**. Run focused tests on exactly two cores, preserve complete paired timing receipts with source/environment and independent auditor + corruption tests. Keep negative outcomes and all source/right limitations. Original CoDeRooMor remains blocked in [data-index #446](https://github.com/Hugloss/data-index/issues/446) / [data-acquisition #562](https://github.com/Hugloss/data-acquisition/issues/562). No generative tokenizer quality gain is claimed from a toy finite-state optimization.
