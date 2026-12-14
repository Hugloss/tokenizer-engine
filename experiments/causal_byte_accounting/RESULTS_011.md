# EXP011 — token-path BPB and exact decoded-byte probability (synthetic only)

**Completed 2026-12-14.** This is an independently reproduced *probability-accounting diagnostic*, not a trained tokenizer experiment. The frozen preregistration is [PROTOCOL_011.md](PROTOCOL_011.md), pre-run commit `e2f8dc3e12d37f672b6e93a633bf0dc3e0ed2c55`; exact evaluated source **`17da20d5d5b6fa02d537536915c445d24670a9c8`**, published before the benchmark run. Exactly two local CPU-affinity cores [0,1], Python 3.13.5. No Swedish gold corpus, BPE/Unigram training, causal LLM training, SNI classification or language-understanding claim.

## Mathematical result

A reversible token vocabulary can contain overlapping byte strings, so a decoded byte string may correspond to multiple token-ID paths. With **properly normalized** next-token conditionals and EOS, `P(bytes) = Σ_{token paths decoding bytes} P(tokens, EOS)`. A chosen path's negative log probability may therefore exceed the negative log probability of the decoded byte string.

The frozen toy vocabulary is `A=b"a"`, `B=b"b"`, `AB=b"ab"`, plus distinct EOS, with each next-symbol probability 1/4 at every step. A target `b"ab"` has exactly two possible tokenizations.

| Measure | Probability | Events incl. EOS | Bits total | Bits per actual UTF-8 byte |
| --- | ---: | ---: | ---: | ---: |
| Canonical path `AB, EOS` | 1/16 | 2 | 4.000000 | **2.000000** |
| Alternate `A, B, EOS` | 1/64 | 3 | 6.000000 | 3.000000 |
| **Exact decoded byte string `b"ab"`** (sum of both paths) | **5/64** | Both paths | 3.678072 | **1.839036** |

**Observed canonical minus exact:** **+0.16096404744 BPB**, exactly matching `2 - log2(64/5)/2`. This is a distinction between *evaluation objectives*, not an optimizer speedup or a better model.

### Other preregistered controls

| Control | Observed outcome | Interpretation |
| --- | --- | --- |
| Unique-tokenization target `b"a"` | One path, chosen and exact both **4 BPB** | Equality when no alternate path has mass |
| Normalized prefix-dependent toy LM on `b"ab"` | Canonical path probability **0.32**, exact byte probability **0.46**; chosen **0.821928 BPB**, exact **0.560147 BPB** | Difference persists under different conditional prefix distributions |
| Unicode / NUL / emoji `å\x00🐎` | **7 original UTF-8 bytes**, seven byte-piece tokens + EOS, 24 bits total or **3.428571 BPB**, exact reconstruction | Individual byte pieces need not independently decode as valid UTF-8; NUL ID is not a padding token |
| Tokenizer prefix revisions, `a` → `ab` | Longest-piece tokenizer changes one previously emitted token ID; bytewise tokenizer changes zero | Prefix revision is a *separate* diagnostic, not proof of an invalid causal LM |
| Long overlapping target with 100-path budget | **Explicit `budget_exceeded` rejection** | Does not misreport a truncated path sum as an exact byte likelihood |
| Non-normalized / missing / extra / nonfinite probabilities | Rejected by tests | Log losses must come from a complete, normalized token+EOS distribution to be treated as sequence probabilities |

### Reproducibility

- [Frozen benchmark](benchmark.py) and [independent mathematical controls](test_accounting.py) with **19/19 PASS**.
- [Bounded receipt auditor](audit.py) and [negative corruption/source controls](test_audit.py) with **6/6 PASS**.
- **25/25 focused tests PASSED twice**, zero errors/failures/skips under `PYTHONHASHSEED=0` and `123` on CPU-affinity cores [0,1]. An independent byte-for-byte source/receipt auditor fully replayed the toy grid in both sessions.
- All six toy checks in a full original **3,366-byte JSON receipt**, original SHA-256 **`18de226d561282160f0ecfb44e0bbbb9156167aee2208eef0e438eea9452705e`**. Preserved losslessly as [receipt_011.json.xz](receipt_011.json.xz), **1,168 bytes**, compressed SHA-256 **`235f227e55ff9a4c29bfae02e9b2dd09445bb2e09a7b704084f23ed3d4c5f06f`**.
- Evaluated source SHA-256: `accounting.py` `4801a9002a4ca2bf7f11b1bce35f0395aa4ad6517ec76bc1f22cc9521459f555`; `benchmark.py` `b44b107b036ff3a2fc8e0d0c1264e6ffc793505b9c568f49d30dc9404e21a997`; original shared `tokenizer_engine.utf8` codec `1a6dab8567c479bb258a34342cbb21b997362ea33452c871351cfdf9727d9cf8`.
- See [VERIFICATION_011.json](VERIFICATION_011.json) for exact commits, environment, test scope and limitations.

### Independently useful task-neutral implementation

`experiments/causal_byte_accounting/accounting.py` exposes `score_token_path`, `exact_byte_string_score` and `prefix_token_revisions`. The probability callback receives only **previous token IDs**; this API contract does **not** independently prove an external model/callback is causal. Exact decoding probability is feasible only for tiny synthetic overlapping vocabularies; exponential path enumeration is capped (default 10,000 complete paths) and never silently truncated.

As a related, separately merged *negative experiment*, [PR #9](https://github.com/Hugloss/tokenizer-engine/pull/9) reports that explicit compound marker preprocessing **increased BPE/Unigram fertility** on synthetic held-out compounds despite complete reversibility. Neither that finding nor the present probability identity establishes a better generative tokenizer. Token fertility, morphological segmentation F1, token-path BPB, exact-byte BPB and causal language-model quality must be reported separately.

### Unresolved gates / no promotion

1. Original rights-reviewed CoDeRooMor bytes and exact CSV schema remain unverified: [data-index issue #446](https://github.com/Hugloss/data-index/issues/446), [data-acquisition issue #562](https://github.com/Hugloss/data-acquisition/issues/562). Nothing was downloaded for this study.
2. **No trained LM and no matched vocabulary/model-parameter/data comparison** was run. No token fertility speedup or compound-prediction improvement is claimed.
3. Full repository suite was **not run**; focused local exact-source snapshots were tested. GitHub Actions were not invoked.
4. Production tokenizers may impose allowed-path restrictions, special tokens, stream-specific byte fallback or irreversible normalization; this exhaustive *toy* sum is not automatically their exact likelihood. EOS policy and model probability normalization must be pinned for future comparisons.

**Outcome:** exact accounting tool and preserved negative controls; important **measurement-correctness discovery**, not a model-quality gain and no tokenizer promotion.
