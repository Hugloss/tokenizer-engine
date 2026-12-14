# EXP025 — Existing public direct `route_word` avoids unneeded full-width top-16 ranking

**Original source-neutral, exact-checkout experimental result completed 2026-12-14.** The protocol [PROTOCOL_025.md](PROTOCOL_025.md) was frozen in commit `1a1baec5c79e86c2e2611b6b522bfc46325ff69e` before model training or timing. This is a comparison of **already public** one-shot APIs, with no change to default routing or trained models. No natural Swedish, pretrained generative tokenization or causal language-model claims.

## Why this test is necessary

EXP024 measured a roughly 13–16× latency penalty for one-shot lexical routing when the caller uses `prepare_compound()`, which **always constructs up to 16 lexical candidates**, before requesting only k=3. But the existing `tokenizer_engine.compound_routing.route_word(top_k=1|3)` calls `splitter.decide(top_k=k)` **once** at the requested smaller width. EXP025 compares those truly cold alternatives head-to-head, with the same word, tokenizer, ordinary decoder and selected k. It also includes ordinary SentencePiece encode+decode as a distinct cheaper function.

## Four genuine SentencePiece models; historical synthetic fixture only

Model grid: BPE512 raw, BPE512 hybrid, Unigram512 raw and Unigram512 hybrid; actual vocab **512/512/379/371**. Each model trains only on the frozen 122 train forms from EXP008/012 with the same byte-preserving SentencePiece 0.2.1 flags; the unmodified synthetic test set has **93 words** and the lexicon 37 authored entries. Neither real Swedish publisher text, vocabulary annotations nor trained model checkpoints were added.

**Exact output gate:** For *every test word in every model*, direct `route_word(k=1)` produced **exactly the same complete public `CompoundTokenRoute`** as `prepare_compound(...).decision_top_k(1) + route_decision`. The same held at k=3. This is **744/744 public route-parity checks**, including all candidate analyses, selected token IDs, source, logical encoder/decoder counters and exact UTF-8 bytes. The single-rank/k3 choices saved the same tokens, including BPE512 raw 198→194, BPE512 hybrid 194→191 and no Unigram gains. **Do not extrapolate this parity to arbitrary densely ambiguous lexical trees**: a beam using k1 directly may order some tied hypotheses differently from pruning a k16 search.

### Actual nine-rotation CPU benchmark (93 test words per arm, no prebuilt snapshots)

| Codec | Ordinary codec-only | Direct `route_word(k1)` | Eager `snapshot16 + route(k1)` | Direct vs eager speedup | Direct cost vs ordinary |
| --- | ---: | ---: | ---: | ---: | ---: |
| BPE512 raw | 0.415 ms | 5.654 ms | 6.628 ms | **1.172×** | 13.63× slower |
| BPE512 hybrid | 0.415 ms | 5.685 ms | 6.721 ms | **1.182×** | 13.69× slower |
| Unigram512 raw | 0.338 ms | 5.574 ms | 6.614 ms | **1.187×** | 16.50× slower |
| Unigram512 hybrid | 0.558 ms | 9.188 ms | 10.976 ms | **1.195×** | 16.46× slower |

Measured separately, k=3 direct calls also beat the eager-snapshot k=3 arm by **1.176× / 1.161× / 1.177× / 1.181×** for the same four models. The source-neutral k=3 direct route was **13.64× / 13.82× / 16.59× / 16.61×** the ordinary codec-only wall time.

Every arm decodes its final selected ID stream using the unchanged SentencePiece model to confirm exact original UTF-8 bytes. Codec-only performs only ordinary encode/decode; route arms additionally validate and score morphological candidates. The comparison is **latency of distinct operations**, not an equal-cost reduction in standard BPE/Unigram encoding.

Nine complete **rotated five-arm rounds per model**, exactly two pinned CPU cores, `PYTHONHASHSEED=0`, Python 3.11.18, SentencePiece 0.2.1: **36 five-way rounds with 180 individual timed arm observations**, not an unpaired timing anecdote. All original raw per-arm nanoseconds and round orders are included in [receipt_025.json.xz](receipt_025.json.xz), with recomputable medians and source hashes. A full `route_word(k=1)` run uses one `CompoundTokenizer.decide(k=1)`, not a hidden second lexical analyzer pass.

## Original receipt, audit and quality boundary

- Original exact checkout: [GitHub Actions #49310849447](https://github.com/Hugloss/tokenizer-engine/actions/runs/49310849447), job `151727670093`. **12/12 independent mutation tests** passed, actual four-model training completed, all original observations and full parity gate succeeded, and the independent receipt audit exited successfully. No skips/failures reported in that focused run.
- Original uncompressed 558,152-byte JSON has SHA-256 `75b4f8224010947b0973c80c6f8a371fe8f9f85e424708a3fab2b71827e6a8ca`. Losslessly compressed `receipt_025.json.xz` is **6,628 bytes**, SHA-256 `3864aa97fd5039461b6da0fb26ab1aed9dfcb9d32f874d294efc690b3972ac46`, Git blob `72348e3417b90f42882b4db6a1bdb8da33acde1b`.
- Complete original 4 ×93 word records report whole/direct k1/k3/eager k1/k3 token counts, source IDs, reason codes, original byte lengths, candidate outcomes, all 744 direct-vs-eager full-dataclass parity flags, known-word protection and any unknown IDs. Original model raw+path-insensitive protobuf SHA-256s, training text SHA256 and all nine raw timing rounds are preserved.
- The [independent no-fitting auditor](audit.py) validates source hashes, the frozen original data splits, per-word output conservation, observed parity flags, model identities/vocabulary, every timing round and mathematically recomputed medians/ratios. The [12 mutation controls](test_audit.py) reject missing models/timing rounds, altered original observations, forged speedups, source tampering, training changes, missing UTF-8 reconstruction and unsafe known-word decisions.
- **Scope limitations:** This remains the historical authored synthetic fixture and only two requested one-shot ranks; no Swedish morphological gold, publication rights, semantic disambiguation, causal LM bits-per-byte, memory peak or production inference. The auditor validates the stored full-route digests' format and per-word counts, not a byte-identical model retrain without its discarded ephemeral model file. Parity is observed on this fixture, not mathematically guaranteed for arbitrary tie-heavy cases.

**Conclusion:** For a caller requesting only one shallow rank, the **already existing** `route_word(k=1|3)` is preferable to preparing a full top16 snapshot for that same request when results match. **~1.17–1.19× less routing latency**, but still **~14–17× the cost** of ordinary SentencePiece encoding. Preserve direct `route_decision` and the opt-in prepared/compiled multi-depth routes for their separate documented use cases; there is no justification to replace standard encoding on this evidence.
