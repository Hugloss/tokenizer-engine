# WSD006 — Two independently frozen Swedish contextual-pair studies

**Both are retained under their original WSD006 label.** The canonical identities are their distinct experiment directories, source protocols, model implementations and immutable original receipts. Neither study was silently renamed or replaced when the other appeared. The public `tools.research_ledger.study_id_collisions()` reports this historical collision from its **already scanned** records, without another filesystem walk.

| Provenance | Nine-feature source-neutral study | Train-IDF/7-feature study |
| --- | --- | --- |
| Experiment directory | [`swewic_context_baselines`](../experiments/swewic_context_baselines/) | [`swewic_prediction`](../experiments/swewic_prediction/) |
| Original protocol | [WSD006](../experiments/swewic_context_baselines/PROTOCOL_WSD006.md) | [WSD006](../experiments/swewic_prediction/PROTOCOL_WSD006.md) |
| Candidate approach | Train-only nine-feature deterministic logistic; fixed window Jaccard; always-same reference | Train-only IDF contextual cosine, seven-feature deterministic logistic, exact-focus reference; always-different baseline; dev-constrained selective abstention |
| Primary publisher | SweWiC 2.0, Gerlof Bouma/Språkbanken, DOI 10.23695/cxtk-xe95 | Same **source edition and SHA-256**, independently acquired and validated |
| Clean held-out cohort | 999 original pairs excluding the exact `dev:4`/`test:455` duplicate | Same 999 clean-case identifiers |
| Best reported primary result | 538/999 (53.85%), 9-feature logistic | 542/999 (54.25%), train-IDF cosine |
| Own fixed baseline | Always same: 500/999 (50.05%) | Always different: 499/999 (49.95%) |
| Source audit | Independent eight source-blob-pinned audit + exact 5,303-byte numerical receipt replay | Full 1,500 per-case archived receipt/source audit; exact independent re-acquisition of all predictions and model coefficients |
| Model promotion | **No** | **No** |

## Avoid the false cross-experiment winner

**542 vs 538 correct does not establish that the train-IDF model is better.** The separate studies have independently frozen source-level protocols, different features, model/reference families, threshold grids, and training procedures. The two headline accuracies share a source cohort; the improvement requires comparing the *same individual test-case predictions*, preferably in a separately fixed exploratory paired analysis. The nine-feature study archived **aggregate numerical confusion counts**, not all 999 binary decisions; recovering a head-to-head would require exact source-pinned replay of the archived frozen implementation. Do not select or tune a new model on this already-seen held-out cohort.

The nine-feature method's paired test against always-*same* yielded **294 newly corrected** cases and **256 harmed** cases, net 38 and two-sided exact `p=0.114556`, not statistically significant at 0.05. Its cold source/feature reuse **2.33×** and warm **4.07×** gains are separate **synthetic component latency** measurements, not semantic quality improvements.

The train-IDF study's exploratory comparison against always-*different* yielded **93 newly corrected** versus **50 harmed** cases; two-sided exact `p=0.00040597` on 999 exact-pair-clean examples. Its train-IDF cosine scored 542/999 while its own logistic scored 531/999; their **paired cosine–logistic p≈0.627** does not establish superiority. Its preregistered 15% desired selected-error policy **abstained on 100% of dev/test cases**; a zero-selected cohort is not a reliable 15%-risk model.

Both sources use original pairwise **same/different** labels. Neither yields a per-occurrence sense ID, approved paraphrase, synonym lexicon, Swedish compound boundary gold, causal bits-per-byte result, generative tokenizer quality, production vLLM throughput or lemma-/domain-disjoint test result.

## Source and replay fidelity

The parallel train-IDF study original code/receipt remains intact. Its archived frozen model/source inputs, **all 500 development and 1,000 test case IDs, original gold labels, all 1,500 per-case predicted probabilities and all model-arm decisions** reproduced exactly after independent re-acquisition of the pinned publisher ZIP. The [archived original receipt](../experiments/swewic_prediction/receipt_WSD006.json) is bound to Git blob `48853d8ce9e9c8472708f6a50b03a8f39e4b9593`.

A strict Python object `==` comparison of a JSON-loaded receipt with the evaluator's pre-serialized in-memory output initially failed. Diagnostics narrowed it to **16 Wilson-interval fields**: Python returned tuples while JSON loads arrays as lists. The independent bounded replay returned **maximum numerical confidence-interval endpoint difference = 0** and exact equality for every non-interval field. Both initial failed and final passing runs remain documented in [the verification record](../experiments/swewic_prediction/VERIFICATION_WSD006.json).

**Independent successful verification:** [GitHub Actions run 49318339813](https://github.com/Hugloss/tokenizer-engine/actions/runs/49318339813), Python 3.11.18, two CPU cores [0,1], 15/15 focused tests under each of hash seeds 0/123, complete source-pinned receipt auditor and fresh 1,500-case replay PASS. The original source-archive check and publisher licenses are not overridden by this research summary. Full original SweWiC 2.0 training/dev/test source license: CC BY-SA 4.0, credit Gerlof Bouma/Språkbanken, DOI 10.23695/cxtk-xe95. No publisher sentence text or trained weight was added by this post-review.

Original evidence: [nine-feature WSD006 report](../experiments/swewic_context_baselines/RESULTS_WSD006.md) and [independent train-IDF WSD006 report](../experiments/swewic_prediction/RESULTS_WSD006.md). Their old IDs are metadata, **not an authorization to join evidence or share model selection state**.
