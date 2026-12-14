# WSD007 — Exact same-case comparison of two frozen Swedish WiC baselines

**Status: completed original source-bound paired measurement, independent replay gate separately recorded.** Precomputed [protocol](PROTOCOL_WSD007.md) committed before this comparison. This is **post hoc** research: the two WSD006 models' standalone 542/999 and 538/999 results were already known before the WSD007 protocol was written. It is not a new independent model-selection or held-out superiority claim.

## Original publisher and unchanged model evidence

- Gerlof Bouma / Språkbanken SweWiC 2.0, DOI `10.23695/cxtk-xe95`; original full train/dev/test license **CC BY-SA 4.0**. Original publisher ZIP SHA-256 `5fe7ec9bf38f643a52a8074b705febaf28eb303efed4554105b2a9fab0d487c1`. **No publisher sentences, metadata or newly trained weights distributed.**
- The **same 999 exact-pair-clean test case IDs**, excluding the known original `dev:4`/`test:455` duplication, were used for both comparisons. The original 1,000-case inventory and separate 997 router-eligible-clean view were retained by WSD005; neither was silently substituted.
- First model: frozen **nine-feature train-only logistic**, WSD006 `experiments/swewic_context_baselines`, archived 5,303-byte source numerical receipt SHA-256 `e8653301b3ee265e0b72b3a3333901101d2d2d6d08a847cd97fc22e0d718d811`, trained-model SHA-256 `7dda619dd0dce38723c48e3c89f58b4d62ce7c7090c251a922a268b509d13d9e`.
- Second model: frozen **train-IDF context-window cosine**, WSD006 `experiments/swewic_prediction`, independently audited 1,500-per-case original result receipt Git blob `48853d8ce9e9c8472708f6a50b03a8f39e4b9593`.
- The source loader fetched the pinned original ZIP **once** and parsed each source split once. All WSD005 original source hash, offset, cohort and known duplicate controls were enforced. The first model was retrained from its **unchanged 4,486 train-only data and original code** solely to reproduce its already-frozen predictions. Its feature SHA values, exact frozen-model digest, 500-case development score, and all original 1,000/999/997 test aggregate scores were required to match the first frozen receipt **before any same-case comparison**. Both original WSD006 auditors checked original source blobs/receipts.

## Results — every one of the same 999 clean test cases

| Joint outcome | Cases | Meaning |
| --- | ---: | --- |
| Both models correct | **359** | Shared success |
| Nine-feature logistic correct; IDF cosine wrong | **179** | Logistic-only correction |
| IDF cosine correct; nine-feature logistic wrong | **183** | Cosine-only correction |
| Both models wrong | **278** | Shared failure |
| **Total** | **999** | Complete original denominator |

The nine-feature method reproduces **538/999 (53.85%)** correct; train-IDF cosine reproduces **542/999 (54.25%)** correct. The **four-case** headline difference is the **183 vs 179 paired discordance**.

**Two-sided exact McNemar/binomial p = 0.8747397248974316.** The independent integer rational numerator/denominator are retained in the original [numerical receipt](receipt_WSD007.json), so no rounded p was trusted as the arithmetic source. A difference of four correct cases is **not convincing evidence of superiority between these methods**. The previously reported significance against *different fixed baselines* cannot be reused as a direct head-to-head claim.

**Exploratory error overlap:** 278/999 (**27.83%**) original test pairs are wrong under **both** frozen models. An **oracle** with access to each case's gold answer could pick one correct result whenever either model succeeds, reaching **721/999 (72.17%)**. That is a **non-deployable, test-label-leaking upper bound**, not an attainable model accuracy, proposed router, trained selector or evidence of safe synonym expansion. A real selector must be trained on different training/dev data, with a newly isolated heldout cohort and proper selection-risk controls.

The test is exploratory **after observing prior independent scores**, not an unseen-test generalization or statistically established direction. Train vs test source domains differ; exact pair disjointness does not guarantee lemma/domain/source disjointness.

## Reusable source-derived information

A new standard-library, task-neutral `tokenizer_engine.paired_binary_eval` exposes:

- `prepare_binary_evaluation(rows, scope)`: reads the caller-supplied iterable **once**, bounds/certifies strict original binary labels/decisions and unique Unicode case IDs, exposes immutable `BinaryEvaluationSnapshot.cases`, a **public read-only `by_case_id` index**, ordered case IDs and exact gold/decision SHA-256 identities. No hidden or global caching and no source-file read.
- `compare_binary_evaluations(first, second)`: uses those caller-owned already-derived ID maps, rejects altered source scopes, gold, case IDs, malformed types and resource overages, and retains full counts for both-selected, one-only-selected and all-abstaining cases. A generic **exact rational two-sided paired p** covers only jointly selected cases; a 100% abstaining method cannot become a quality win by discarding rows.
- [Public API guide](../../docs/PAIRED_BINARY_EVALUATION.md) and [10 focused test cases including 324 exhaustive tiny oracles](../../tests/test_paired_binary_eval.py). The new snapshot index is an explicit reusable method, **not an experimentally demonstrated speedup**. No timed comparison was performed, so no component leaderboard speed entry is claimed.

## Original result, negative attempts and qualification

- **Original real-data run:** [GitHub #49322231725](https://github.com/Hugloss/tokenizer-engine/actions/runs/49322231725), Python 3.13.18, CPU affinity [0,1], hash seed 0. Public paired-evidence tests **10/10 PASS under each hash seed 0/123**; experiment source-gate tests **4/4 PASS under each hash seed**. Fresh original ZIP read once, original frozen first-model and second receipt verified, 999 same-case comparisons completed. Numeric aggregate receipt [`receipt_WSD007.json`](receipt_WSD007.json), **2,074 bytes**, SHA-256 `e2713ea3286fa0ae5e0ee6780eb04d2a09869f38aa8fe3574ffad6ddae34feaa`. It contains no publisher sentence, model weight or raw individual prediction/label/ID.
- **Preserved initial failure:** [run #49321997344](https://github.com/Hugloss/tokenizer-engine/actions/runs/49321997344) passed all ten public tests under both hash seeds and all four source-gate tests under seed 0, but one source-gate negative test failed under seed 123 because it invoked a strictly seed-0-only replay path without locally scoping that environment. **The real-data run was skipped.** The test was corrected without changing the model or original publisher source, and the complete follow-up passed.
- [Independent no-fitting original receipt auditor](audit.py) and [tamper controls](test_audit.py) recompute the exact paired rational p, all joint-success/error counts, original 999-case conservation, source/checksum/model pins, and reject forged model-superiority promotion. A separate clean checkout runs it and performs another pinned original-source replay; no model architecture or threshold tuning is authorized.
- No new model variant was fit for selection, and no new test cohort was used to choose a classifier. Original WSD006 protocols, model implementations and raw receipts remain unchanged. No generative tokenizer, autoregressive model, learned Swedish per-word sense inventory, compound segmentation score or statistically established cross-model winner is claimed.

**Conclusion:** the observed **542 vs 538 correct** is overwhelmingly explained by balanced per-case disagreements (183 vs 179). Preserve both models, their independent reference comparisons and all negative cases. Do not select either one from this result alone.
