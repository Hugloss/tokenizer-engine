# WSD006 — First leak-checked Swedish contextual-pair predictions

**Completed 2026-12-14.** This is a **Level 2 real-Swedish pairwise same/different benchmark** on verified SweWiC 2.0 data, not a fully learned per-occurrence word-sense inventory, a morphological compound segmenter, a synonym retriever, or a generative-language-model tokenizer.

- **Source/publisher:** Gerlof Bouma, SweWiC 2.0, Språkbanken (2023), DOI [10.23695/cxtk-xe95](https://doi.org/10.23695/cxtk-xe95). Full train/dev/test package: **CC BY-SA 4.0**. Original ZIP/member SHA-256 identities are inherited from frozen [WSD005 source audit](../swewic_evaluation/RESULTS_SOURCE_WSD005.md). No original sentence, source file, source example, gold-pair content or trained weight is committed.
- **Preregistration:** [PROTOCOL_WSD006.md](PROTOCOL_WSD006.md), commit `78fba5416de480349794f60172adcdd96c07caaf`. Implementation, feature tests and benchmark source frozen **before real prediction/timing** at commit `8bd277d7ad794b5947a07114b78469f0d686b2f9`. Existing WSD001–005 source, original lexical models and receipts were not changed.
- **Exact clean runner:** Python **3.13.18**, CPU affinity **[0,1]**, hash seed **0**; original result from GitHub Actions [49307522682](https://github.com/Hugloss/tokenizer-engine/actions/runs/49307522682). Clean checkout real-data **exact-byte replay** in separate [49308037171](https://github.com/Hugloss/tokenizer-engine/actions/runs/49308037171): same 5,303-byte original numerical receipt and identical SHA-256 `e8653301b3ee265e0b72b3a3333901101d2d2d6d08a847cd97fc22e0d718d811`.
- **Original unfiltered publisher inventory:** 4,486 train, 500 development and 1,000 test examples. One exact source-pair duplicate `dev:4`/`test:455` prevents calling unrestricted test split pair-disjoint. The **primary** clean cohort contains **999** exact-pair-clean cases; a second 997-case subset additionally requires both word spans to satisfy the existing word-router contract. All original 1,000 test examples remain in a separate *contaminated diagnostic*, with no silent dropping.

## Frozen three-way test comparison

All three approaches predict a binary *same sense?* for every case; coverage is 100% in these arms. The source labels do NOT identify correct per-occurrence sense IDs.

**B0** is an always-same majority reference. **B1** uses only contextual-window Jaccard at fixed threshold 0.15 (no fitting). **B2** is nine task-neutral context-pair features with a frozen 250-step deterministic full-batch logistic fit on **train only** (L2 0.03, step size 0.25), then one cutoff chosen from the **predeclared seven values** on development only. The chosen B2 cutoff was **0.50**, without test tuning. No pretrained embeddings, Swedish dictionaries or original publisher metadata were model inputs.

| Cohort / evaluated original rows | B0 always same | B1 fixed overlap | B2 trained context | B2 errors |
| --- | ---: | ---: | ---: | ---: |
| Development, 500 (cutoff-selection only) | 250/500 (**50.00%**) | 263/500 (**52.60%**) | 279/500 (**55.80%**) | 221 |
| **Clean test, 999 (primary)** | 500/999 (**50.05%**) | 514/999 (**51.45%**) | **538/999 (53.85%)** | **461** |
| Router-eligible clean test, 997 | 500/997 (**50.15%**) | 512/997 (**51.35%**) | **536/997 (53.76%)** | 461 |
| Original test, 1,000 (**leakage-affected diagnostic**) | 500/1000 (50.00%) | 515/1000 (51.50%) | 539/1000 (**53.90%**) | 461 |

### Effect size, error strata and important negative result

B2 on the primary 999-case clean cohort had **244/500 same-sense** examples correct, **294/499 different-sense** examples correct. Its observed 95% Wilson interval for single-model clean accuracy was **50.75%–56.92%**.

**But the paired comparison against B0 does not establish a statistically significant improvement:** B2 corrected **294** B0 mistakes (negative class) while introducing **256** errors on B0's originally correct positive cases, net **+38** correct decisions. The **exact two-sided McNemar/binomial discordance test p = 0.1145561**, above 0.05. These predictions are correlated; treating two Wilson intervals as if they were independent would exaggerate evidence.

B1 is heavily biased toward predicting different senses: it correctly identifies **26/500 positive** cases and **488/499 negative** cases on clean test. Its 51.45% headline accuracy is not a robust semantic result. B2 also leaves 461/999 mistakes. Neither approach reaches a justified real-Swedish model promotion threshold. This result is **qualified limited Level 2 evidence**, not a Level 3 independent model superiority finding.

## Explicit, inspectable derived context information

`tokenizer_engine.context_features` adds a **public** `PreparedMentionContext` snapshot:
- Original `ContextDocument` fingerprint, exact Unicode/UTF-8 offsets and focus evidence, **full and local context tokens with focus excluded**, adjacent tokens, local bigrams and character trigrams.
- `compare_prepared_contexts(left, right)` returns a typed, immutable **nine-element symmetric feature vector** without repeatedly reading original text. Even punctuation-containing or multiword annotated focuses may be prepared if exact source spans match.
- No global hidden cache, trained sense ID, normalization of original text, target leakage, source-specific Swedish vocabulary or automatic synonym expansion.
- Source scanner reads the already pinned publisher ZIP and **each original JSONL member once**, then passes immutable parsed `ReadSplit` records to source audit and all consumers. The full source/test schema, source hashes and leakage checks remain those already independently established by WSD005.

## Separate work-reuse experiment: four consumers per source

The preregistered source-only speed benchmark used **128 authored fictional context pairs** × **four independent consumers** (512 total comparisons per timing batch), fixed inputs, two CPU cores, nine alternating pairs. It measures **context-feature reuse**, not trained Swedish prediction:

| Synthetic component operation / 512 comparisons | Median |
| --- | ---: |
| Recompute context features for each consumer | 9.806662 ms |
| Compile once and reuse, **including** compilation | **4.204857 ms — 2.3322× faster** |
| Already prepared snapshots, warm repeated reads | **2.410949 ms — 4.0676× faster** |

The initial preparation measured **1.708629 ms** in one additional **single observation** (not a median). No regression was observed on this one artificial repeated-consumer workload, but one-shot/small cases, peak heap memory, different CPUs and end-to-end model inference cost were not measured. Only this specific component may enter the benchmark ledger.

## Original receipts, replay, and verification limits

- [Raw real Swedish numerical receipt](receipt_WSD006.json), 5,303 bytes, SHA-256 `e8653301b3ee265e0b72b3a3333901101d2d2d6d08a847cd97fc22e0d718d811`: original numeric train/dev/test source digests, model digest **without weights**, the seven fixed cutoff choices, every aggregate confusion count and Wilson interval for all four cohorts.
- [Raw synthetic 9-pair timing receipt](receipt_reuse_WSD006.json), 1,607 bytes, SHA-256 `c0f100106e512e5d50855326ef354b6a1668f16716741b157aa386bb8f94214e`. All 9 paired original timings plus single first-prepare cost retained, no outlier removal or best-run selection.
- [Independent no-model-fit source/blob, score, receipt and timing auditor](audit.py), with [tamper tests](test_audit.py). Eight frozen implementation/source files are pinned to Git blobs; original raw SHA-256 protects even nonmedian timing changes. Exact paired baseline significance is recomputed independently of the model-fitting code.
- **Clean checkout run [49307522682](https://github.com/Hugloss/tokenizer-engine/actions/runs/49307522682):** six public feature tests and seven source/fit tests PASS under each hash seed 0,123, no skips. Source-gated original downloaded once and scored; nine-pair synthetic component timing completed.
- **Separate audit/replay [49308037171](https://github.com/Hugloss/tokenizer-engine/actions/runs/49308037171):** 15 experiment/model/auditor tests and six public feature tests PASS under each hash seed 0,123. Original publisher ZIP was reacquired and its source checks re-applied; **identical entire real numerical receipt** reproduced byte-for-byte, not merely similar accuracy.
- No full package-wide Torch/neural suite, unseen-lemma/domain-disjoint evaluation, Swedish compound gold benchmark, calibration study or trained per-occurrence lexical sense inventory was tested. Source-level exact pair disjointness alone is weaker than source/lemma domain independence.

**Decision:** Preserve this as a reproducible **first real Swedish task baseline with a small but statistically unconfirmed paired gain**, alongside a separately measured reusable context-feature component optimization. Do **not** promote B2 as a proven better language understanding model or assume the real Swedish dataset covers compound segmentation quality.
