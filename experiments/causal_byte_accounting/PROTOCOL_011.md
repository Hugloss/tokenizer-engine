# EXP011 — token-path BPB versus exact byte-string likelihood

**Pre-execution protocol, 2026-12-14.** Based on merged `tokenizer-engine` at commit `8425a40d3c97546baf2b4fc6b4b99ece460f3ef2`. This study is independent of real Swedish acquisition and already merged EXP008–EXP010 experiments. No corpus, fit, score or model result has been observed for EXP011 at protocol time.

## Research question

Can a *reversible* subword/compound tokenizer report a low causal **token-path** bits-per-UTF8-byte (BPB) while that number is **not the exact probability of the underlying byte string** under the same token-level generative model?

**Hypothesis H1 (mathematical):** When multiple valid token-ID sequences concatenate to the same bytes and a normalized autoregressive model gives all these sequences nonzero probability, `P(bytes) = sum_paths P(tokens, EOS)` exceeds the probability of one arbitrarily chosen canonical path. Consequently `-log2(P(canonical tokens,EOS))/byte_count >= -log2(P(bytes))/byte_count` (assuming the score includes EOS), with strict inequality when other paths have positive mass.

**H2 (negative control):** If a byte string has exactly one supported tokenization path, the two BPB calculations agree. Another control will use a prefix-dependent model to verify actual causal-prefix callback arguments rather than merely multiplying unconditional marginals.

**H3 (separate diagnostic):** Some ordinary deterministic tokenizers revise previously emitted tokens when a longer word prefix arrives. Count revisions of previously *completed* token IDs, but do **not** call this an inherent causality violation, language understanding failure, or tokenizer quality metric. A causal token model consumes its own prefix, which need not be the same as a canonical tokenization of every earlier text prefix.

This is a research/evaluation contract, not evidence that an existing CompoundTokenizer or a BPE/Unigram model is better for language generation.

## Exact synthetic mathematical fixtures

1. **Overlapping vocabulary** IDs `A=b"a"`, `B=b"b"`, `AB=b"ab"` and unique EOS. Every next-token distribution is uniform over these four symbols (probability 1/4). Target bytes `b"ab"` have *two* valid token paths:
    - canonical `AB,EOS` with P=1/16, NLL **4.0000 bits**, **2.0000 token-path BPB**;
    - alternate `A,B,EOS` with P=1/64;
    - exact byte-string P=5/64, NLL `log2(64/5)`, BPB `log2(64/5)/2 ≈ 1.8390`. Preserve the exact probability and difference.
2. **Unique path** for `b"a"` with same vocab: `A,EOS`, P=1/16 and exact/canonical 4 BPB.
3. **UTF-8/NUL controls:** target `"å\x00🐎"` reconstructed from raw byte-piece tokens (including tokens ending inside a multibyte Unicode scalar); scorer must compare complete raw UTF-8 bytes, not decode each token piece as UTF-8. Byte IDs 0–255 remain distinct from neural PAD.
4. **Prefix-dependent probability control:** a normalized per-prefix conditional probability table with different distributions after `A` and `AB`; compare exhaustive independent enumeration with the exact-byte sum. Reject non-normalized, missing, NaN and extra symbols.
5. **Overlapping long-input explosion control:** cap the exhaustive byte-path enumeration at **10,000** complete paths; fail explicitly as `budget_exceeded`, never silently return a partial mass as exact.
6. **Online token-revision illustration:** at `"a"` encode `A`, at `"ab"` encode `AB`; count one token-prefix revision. Byte-by-byte encoder `A,B` counts zero, but no language-model improvement follows.

## Implementation and measurement contracts

- Reuse `tokenizer_engine.utf8.encode_utf8` for strict lossless bytes (including Swedish text, NUL and emoji); no arbitrary normalization.
- Introduce **task-neutral, standard-library-only experimental methods** in `experiments/causal_byte_accounting/` with explicit full vocabulary `{token_id: nonempty bytes}`, unique EOS, and normalized next-token log-probabilities **for every vocabulary token and EOS**. A scalar score without normalization proof must never be treated as a language-model probability.
- Evaluate a specified deterministic token-ID path, including an explicit EOS event, using `-sum log2 P(t_i | previous token IDs)` divided by the original UTF-8 byte count. Preserve token count, byte count and log probability separately. Callbacks receive **only** the previously consumed token IDs, not future tokens. This interface cannot prevent a malicious callback from reading closed-over future data; no claim of verified causal model internals follows from passing the API.
- Independently enumerate **all possible** token sequences that reconstruct the exact bytes for a *tiny* target and sum complete token + EOS probabilities in log space. Test versus small brute-force references. This is diagnostic only; no claim of practical tractability for arbitrary vocabularies or sequences.
- Report `token_path_bpb`, `exact_byte_string_bpb`, path count, tokenizer prefix revision count, UTF-8 reversibility and computation budget separately. Do not equate token fertility, BPB, segmentation F1, generative perplexity or semantic understanding.
- Use fixed toy settings, no training or real input sources, two local CPU cores, zero heavy CI. Immutable original receipt, full negative result, source SHA-256, independent corruption/audit tests and no model promotion required before merging.

## Scientific boundaries

A deterministic tokenization path is an injective mapping from bytes into token-ID sequences if reversible, but a token-level autoregressive model can assign positive probability to **other token sequences with identical decoded bytes**. Summing only one path is therefore a lower bound on byte-string probability, not necessarily its exact value. The exact sum is a finite toy analysis over positive-length pieces; it does not prove that the scorer is appropriate for every deployed model (e.g. special control tokens, byte fallback semantics, grammar restrictions, streaming tokenization).

A future matched comparison of learned BPE, SentencePiece Unigram, reversible compound segmentation and causal LM training must separately pin **vocabulary, model parameter budget, training text, splits, EOS policy, normalization and inference cost**, and report both path-based BPB and what form of byte likelihood is actually computable. No original CoDeRooMor dataset or legal-use approval is introduced here.
