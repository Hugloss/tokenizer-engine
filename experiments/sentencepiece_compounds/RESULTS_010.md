# EXP010 — Matched-cap SentencePiece BPE and Unigram with compound boundary markers

**Status: completed negative result (2026-12-14), no tokenizer promotion.** Eight small subword models were trained on the EXP008 authored Swedish-inspired fixture, using an identical raw-word corpus and identical supplemental 37-word lexicon across policies. Compound-aware runs inserted a **user-defined marker** `<|cmp|>` at *predicted*, not oracle, lexical boundaries and paid for each marker as an output token.

## Frozen protocol and provenance
- [Pre-fit protocol](PROTOCOL_010.md) committed at [`b1a4712`](https://github.com/Hugloss/tokenizer-engine/commit/b1a47121f7982acf36a17675d2a7d494b2b7c1d4).
- Frozen benchmark source and 4 pre-fit tests committed before models were trained at [`13253d6`](https://github.com/Hugloss/tokenizer-engine/commit/13253d66b6f0bb499896dd8dd8c2458d470bf203); SHA-256 verified against GitHub source.
- Synthetic inputs: **122 train, 98 validation, 93 test forms**; exact full forms disjoint. The same 37-word caller lexicon is available to both policies; compound-only mode uses it additionally for deterministic presegmentation, an important extra source of structured information.
- **8 fits:** SentencePiece 0.2.1, BPE and Unigram, two **requested** caps (384 and 512), raw versus compound-aware. Byte fallback, no Unicode normalization/dummy prefix, fixed trainer flags, exactly two CPU affinity cores `[0,1]`, numerical threads 2. Models/checkpoints remain uncommitted; model SHA-256s retained in original fit receipts. No hosted Actions.
- Both policies trained on **1,013 sentences**, representing **11,366 original UTF-8 bytes**; the marker-aware training data included **1,544 explicit markers**, adding **10,808 extra marker bytes** to its prepared training file (22,174 bytes total). This auxiliary information was **not free**, and training bytes after preprocessing are not equal.

## Held-out tokenization (n=93, all markers counted)

| Family | Requested cap | Actual raw / aware vocab | Raw tokens | Aware tokens | Aware minus raw | Change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BPE | 384 | 384 / 384 | 215 | 372 | **+157** | **+73.02%** |
| BPE | 512 | 512 / 512 | 198 | 369 | **+171** | **+86.36%** |
| Unigram | 384 | **379 / 330** | 338 | 555 | **+217** | **+64.20%** |
| Unigram | 512 | **379 / 330** | 338 | 555 | **+217** | **+64.20%** |

Every arm achieved **93/93 exact UTF-8 round trips** and **zero unknown-token failures**. Each compound-aware test run emitted 138 boundary-marker tokens. Even disregarding those 138 explicit markers (which would be an unfair accounting), the compound-aware models still use more subword tokens: BPE 234 vs 215, BPE 231 vs 198, Unigram 417 vs 338.

**Interpretation:** marker-based compound awareness is *worse* for token efficiency on this controlled fixture, even though its lexical boundaries were accurate in EXP008. Training raw BPE/Unigram on whole words can exploit repeated subword structure without needing explicit extra boundary tokens. No gain in compression or generative quality is established.

**Budget qualification:** BPE models actually allocate the requested 384/512 pieces, but Unigram fits plateau at 379 (raw) and 330 (aware) under `hard_vocab_limit=False`. Unigram rows therefore compare **equal requested caps, not equal realized model sizes**. There is no justified "matched-parameter" or "matched-capacity" causal claim for those rows.

## Full evidence, independent audit and replay
- Original **383,474-byte** JSON receipt retains all **8 completed models** and **1,528 per-word test/validation outcomes**, fit source/config/version and model-byte SHA-256 (models were intentionally not committed). SHA-256: `c8add10410b5a14fa5f3f19dd2945ba2635a598977dcb6a7f230db6daf1ea4bb`.
- Complete original per-row evidence is losslessly reconstructable from committed [`receipt_010.packed.json.xz`](receipt_010.packed.json.xz), **2,768 bytes**, SHA-256 `066a943d6434695a7b4c339eccfd7edde01f89baea935ffcbdfd50260dbaf7e4`.
- [Independent auditor](audit.py) checks original receipt SHA-256, frozen source bytes, exact model/arm grid, requested/actual piece caps, equal raw training inputs, marker overhead, all group-level token sums, byte costs, exact round-trip counts and all four paired comparisons.
- **Independent eight-fit replay:** A second complete training run with the same frozen source, two-core policy and training inputs reproduced **all 1,528 per-word outputs and every aggregate token-count metric exactly**. The resulting serialized `.model` file SHA-256s differed across all eight fits. Therefore model-file bytes are **not claimed deterministic**, and the recorded hashes serve as per-run fingerprints, not guaranteed reproduction targets. The cause of the byte difference has not been independently established.\n\n**9/9 focused local controls PASSED after fixing the audit import-path issue and an ineffective corruption mutation** (4 pre-fit tests + 5 post-fit receipt/integrity tests), zero failures, errors or skips. Initial combined test run failed due test-harness issues; the corrected run passed. **Full repository suite was not run**.
- Optional experiment dependency: `sentencepiece==0.2.1`; core tokenizer-engine stays standard-library-only. Replay from root:

  ```bash
  python -m pip install sentencepiece==0.2.1
  PYTHONPATH=src:experiments/sentencepiece_compounds taskset -c 0,1 \
    python -m unittest discover -s experiments/sentencepiece_compounds -p 'test_*.py' -v
  PYTHONPATH=src:experiments/sentencepiece_compounds taskset -c 0,1 \
    python experiments/sentencepiece_compounds/audit.py
  PYTHONPATH=src:experiments/sentencepiece_compounds taskset -c 0,1 \
    python experiments/sentencepiece_compounds/benchmark.py \
    --source-commit 13253d66b6f0bb499896dd8dd8c2458d470bf203 \
    --output /tmp/exp010-new-receipt.json
  ```

This study is *not* a causal language-model bits-per-byte experiment. A real generative tokenizer can optimize an additional objective such as autoregressive next-byte log loss and may behave differently. All fixtures are authored synthetic, and source/lemma-disjoint Swedish test remains outstanding.

## Next hypothesis — EXP011
Test **marker-free** compound-aware encoding: train subword models on constituent surfaces, then tokenize each predicted component separately and concatenate the IDs. The decoder must reconstruct the original full word from the **ID stream alone**, without stored boundaries, separate output channels or hidden side-information. Compare exact byte roundtrips and token counts on unseen recombinations. This is a new, preregistered source-frozen experiment; EXP010 is retained unchanged, including this negative result.
