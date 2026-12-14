# EXP022 — Typed source-only lexical compilation, without unused initial DP

**Completed 2026-12-14.** This is an opt-in, source-bound, standard-library component improvement. No pretrained tokenizer, Swedish gold annotation, sense disambiguation, next-token modeling, causal BPB or vLLM throughput was tested.

## Provenance and public API

- [Protocol](PROTOCOL_022.md) committed before implementation as `3c4e38ae48ea9e65d423d84cde0513b2e23e10d3`.
- Frozen implementation, test and timing source at `c6bc7daab60e1b6cdec7c2796b66ad321930d32f`. Historical EXP018 and EXP020 code, timing fixtures, auditors and receipts were not changed.
- `CompiledLexicalSource`: an immutable, type-checked source graph with original Unicode and UTF-8 byte offsets, source edges and atomic binary64 score units, **without** an unused ranking.
- `compile_compound_lexical_source(splitter, word)`: calls the original splitter's lexical `_edges` only once per codepoint, retains its graph and scores, never performs first-pass ranking DP.
- `rerank_lexical_source(source, policy)`: uses the **existing** EXP020 exact reranker via an internal compatibility view and returns a complete `CompiledStableCompoundRanking`. The caller cannot see an incomplete ranked object; no hidden global caching.

The complete [API guide](../../docs/SOURCE_ONLY_LEXICAL.md) documents exact scope, argument budgets, explicit policy choice and immutability. Source identity/provenance remains the caller's responsibility.

## Exact clean-checkout correctness

- Frozen EXP018 original fixture: three authored synthetic arms × 64 words = **192** lexical source comparisons, preserving **all** stored edges, atomic score units, source edge count and byte offsets.
- Three frozen EXP020 score policies × 192 words = **576/576** complete ranked output comparisons against **both** the original EXP020 reranker and a freshly compiled EXP018 ranking. This covers ranking order, exact dyadic score units, path and Unicode/UTF-8 offsets, status and DP update counts. All resulting surfaces roundtrip to original bytes.
- Source-only and output regression tests ran on a **clean actual GitHub checkout**, Python **3.13.18**, two CPU cores **[0,1]**, hash seeds **0 and 123**, with **5/5 focused API tests and 1/1 full-grid tests per seed PASS**, zero failures or skips.
- Separate independent receipt auditor then replayed **576/576** full rankings and all **27** original paired observations. **7/7 forgery and audit tests passed under each hash seed**. The clean-checkout audit workflow completed successfully. No optional Torch extra or complete package-wide test suite was run.

## Original preregistered paired measurement

Nine interleaved pairs per arm, `PYTHONHASHSEED=0`, exactly two CPU cores. Each complete cold-first-use timing includes compiling 64 input words' lexical source and reranking them under all **three** numerical policies; it does not omit compilation cost.

| Frozen synthetic workload, 64 words × 3 policies | Existing EXP020 first source and reranking | EXP022 source-only build and reranking | Cold speedup |
| --- | ---: | ---: | ---: |
| Sparse Swedish-like fictional | **5.286555 ms** | **4.467705 ms** | **1.1833×** |
| Medium fictional a/b ambiguity | **59.773430 ms** | **31.473948 ms** | **1.8991×** |
| Dense fictional equal/near ties | **2283.530552 ms** | **525.090583 ms** | **4.3488×** |

**Source build alone, measured as one separate sample per arm (not a median):** baseline versus typed source-only is sparse **1.974003→0.998548 ms** (1.98×), medium **32.851965→4.033524 ms** (8.14×), dense **1792.035897→15.475603 ms** (**115.8×**). This isolated build result excludes policy reranking and is not interchangeable with the cold speedups above.

The source-only compiler still scans and validates each retained lexical edge; the measured gain comes primarily from **not calculating an unused exact top-k ranking** before policies are reranked. The EXP020 reranking algorithm itself is unmodified. Peak Python heap memory, model loss and real-world usage were not measured.

## All completed observations retained

- [Original uncompressed raw JSON receipt](receipt_022.json): **7,830 bytes**, SHA-256 `139f85b2e1e026cec4e95479e8902a0c2a083dfaf998c08b88131693ffce0a61`, 27 full alternating pairs and 3 build-only cost samples. [Independent pinned auditor](audit.py), [forgery controls](test_audit.py) and [verification record](VERIFICATION_022.json).
- A GitHub push generated an **additional, unplanned but completed** exact same-source benchmark. Its 27 paired timings and 3 source-build observations are preserved **separately**, with no substitution, tuning, or pooling into the original medians: [repeat 1 receipt](receipt_022_repeat1.json), SHA-256 `998020d2b419d95c1a290f8f95a0745e5ccc0ba5319cf54f1a49cf04cbb2adae`.
- Repeat 1 yielded cold speedups **1.1853× sparse**, **1.9287× medium**, **4.5252× dense**. Its absolute times were higher on that run (sparse **6.470872→5.459382 ms**, medium **73.808925→38.268092 ms**, dense **2899.667980→640.782621 ms**), demonstrating why absolute timing numbers should not be carried between runs unqualified. The separate repeat was not preregistered as a second independent environment or full statistical replication.
- The original pinned auditor validates source hashes and full ranking replay. It was executed on the original receipt; repeat 1 is retained as **supplementary raw evidence**, not presented as an independently audited primary study.

## Limits and decision

The original experiment and supplementary repeat both show speedups on all **three** fictional arms. Unlike EXP020's sparse-source first use, no first-use regression was observed **in this grid**. That does not prove a universal speedup; different lexicons, tokenizer codecs, number of policies, memory budgets and CPUs may reverse the result.

The new API is **opt-in**. Retain the old EXP018 `compile_stable_compound_rank` if its original top-k ranking is needed directly; use EXP022 when a caller wants several policies on the **same frozen lexical evidence** without paying for an unused initial ranking. No Swedish-data licensing or LLM improvement has been established.
