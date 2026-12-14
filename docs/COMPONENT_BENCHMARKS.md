# Tokenizer-engine — Isolated component benchmarks

This is **not** a leaderboard of complete language models, tokenizer accuracy or compound-segmentation quality. It records source-anchored measured improvements to reusable *components*, including cost tradeoffs and negative results. No result here implies a new generative model beats a public baseline.

## WSD003-L — One indexed lexical lookup versus repeated source scan

| Attribute | Measured / recorded |
| --- | --- |
| Component | Exact lexical surface-to-sense lookup |
| Data | 1,500 fictional forms, 10,000 queries, 75% hits, fixed seed 12033 |
| Baseline | Scan all original forms per lookup (prebuilt sense-id map supplied for free) |
| Candidate | Immutable `SenseLexicon.surface_index`, built **once** |
| Correctness | 10,000/10,000 queries have identical answer tuples |
| Standardization | 2 CPU cores (0,1), Python 3.13.5, 5 paired timing repetitions |
| Median scan time, 10k lookups | 0.259697 s |
| Median indexed time, 10k lookups | 0.010976 s |
| **Steady-state speedup** | **23.6598×** |
| Initial index construction | 0.076903 s |
| **First 10k including build** | **2.955×**, not 23.66× |
| Estimated break-even for build | **3,091.9 lookups** |
| Unfavorable case | Fewer than ~3,092 lookups may favor a one-off scan |
| Inputs/receipts | [Pre-run protocol](../experiments/sense_lexicon/LOOKUP_PROTOCOL_WSD003.md), [complete results](../experiments/sense_lexicon/LOOKUP_RESULTS_WSD003.md), [raw timing JSON](../experiments/sense_lexicon/receipt_lookup_WSD003.json), [independent audit](../experiments/sense_lexicon/audit_lookup.py) |
| Rights | All word forms fictional and independently authored; no external lexical data |
| Release status | Engineering-only benchmark; no real-language tokenizer or WSD model promotion |

The source-derived provenance API exposes this as the **`WSD003:LOOKUP` evidence family**, including its own `LOOKUP_PROTOCOL_WSD003.md`, `LOOKUP_RESULTS_WSD003.md`, `receipt_lookup_WSD003.json`, and `audit_lookup.py`. These are **not** primary WSD003 experiment receipts; no source or performance numbers have been remeasured.

The entry includes **full build cost**, because a cache/index that wins on repeated lookups may lose on short-lived workloads. Every new measured optimization, including an isolated arithmetic or lexical component, should have its own entry with an explicit reference baseline, hardware, corpus, protocol, raw receipt, negative controls and limits. Do not rank incompatible workloads together.

## EXP019 — Word-and-codec scoped reuse of reversible route evidence

This is a **separate, paired, real-checkout component experiment**, not an end-to-end tokenizer model benchmark. See the [frozen protocol](../experiments/route_session/PROTOCOL_019.md), [results](../experiments/route_session/RESULTS_019.md), [nine-pair raw receipt](../experiments/route_session/receipt_019.json), [independent auditor](../experiments/route_session/audit.py), and [verification record](../experiments/route_session/verification_019.json).

| Frozen arm; 313 authored forms, two CPU cores | Direct median | Reuse median | Direct ÷ reuse | Reusable result |
| --- | ---: | ---: | ---: | --- |
| Cheap deterministic byte/ID codec, k=1/3/8/16 | 33.278 ms | 39.004 ms | **0.853×** | **Regression; reject as default** |
| Artificially expensive deterministic codec, k=1/3/8/16 | 161.288 ms | 71.097 ms | **2.269×** | Positive component-only case |
| Cold single-route k=3 | 10.525 ms | 18.252 ms | **0.577×** | **Regression; direct preferred** |

All 1,252 repeated routes have exactly equal selected IDs, original UTF-8 bytes and full candidate evidence between arms. Physical encoder calls decrease 3,724→931 (**−75%**); decoder calls decrease 2,504→626 (**−75%**). Session cache counters expose 2,793 encode hits and 1,878 decode hits. Median results use **nine interleaved pairs each**, with hashes of **all original observations**, not just medians. Source: a completed focused GitHub Actions run on the actual commit (Python 3.14.4, Linux, affinity [0,1]); temporary workflow was deleted after success.

**Caution:** The expensive arm simulates costly codec work by repeating SHA-256, not by running SentencePiece, vLLM or a generative model. Cheap repeated use and cold one-shot use are slower. The only supported admission policy is opt-in reuse when a **single unchanged codec** repeatedly consumes an **identical source word** and measured callback costs make caching worthwhile. No real Swedish, trained tokenizer or causal LM speedup is shown. Do not rank this benchmark with WSD003-L or a full-model leaderboard.

## EXP018 — Exact-dyadic lexical rank reuse (concurrent merged study)

The independently merged EXP018 study introduces an **opt-in** compiled lexical lattice and mathematically stable summation of already-rounded binary64 contributions, not an exact real-logarithm optimizer. Its top-k views reuse a frozen ranking; a 128-word Fraction oracle validates small synthetic examples. Both timing regressions are retained:

| Synthetic lexical workload, 64 words / arm | Old float analyzer | Exact-dyadic compiler | Old ÷ exact |
| --- | ---: | ---: | ---: |
| Sparse | 1.323 ms | 1.923 ms | **0.688× regression** |
| Medium | 31.658 ms | 32.721 ms | **0.968× regression** |
| Dense ambiguous | 1,848.248 ms | 1,807.005 ms | **1.023× modest gain** |

Authoritative independent [protocol](../experiments/stable_compound_rank/PROTOCOL_018.md), [results](../experiments/stable_compound_rank/RESULTS_018.md), [frozen XZ receipt](../experiments/stable_compound_rank/receipt_018.json.xz), [auditor](../experiments/stable_compound_rank/audit.py), and [API guide](STABLE_COMPOUND_RANKING.md). Python 3.13.5, exactly two CPU cores, 9 paired rounds in each of 3 experimental arms. The numerical score semantics differ by design; no improvement in real Swedish morphology, semantic disambiguation, pretrained tokenization or LM inference is established. The legacy scorer remains the default. **Do not rank EXP018, EXP019 and WSD003-L together without identical work and input controls.**

## EXP020 — One lexical source, multiple exact score policies

This is a **separate source-frozen component study**, not a trained-tokenizer or production language-model speed benchmark. Its [frozen protocol](../experiments/policy_lattice_reuse/PROTOCOL_020.md), [full results](../experiments/policy_lattice_reuse/RESULTS_020.md), [original receipt](../experiments/policy_lattice_reuse/receipt_020.json.xz), [independent auditor](../experiments/policy_lattice_reuse/audit.py), [verification record](../experiments/policy_lattice_reuse/VERIFICATION_020.json) and [API guide](POLICY_LATTICE_RERANKING.md) are all preserved.

| Frozen synthetic workload, 64 words × 3 policies | Fresh EXP018 exact compilation / 192 | Reused EXP020 reranking / 192 | Warm component speedup | First use **including** source compile |
| --- | ---: | ---: | ---: | ---: |
| Sparse Swedish-like | 5.954501 ms | 3.652367 ms | **1.6303×** | **0.9543× regression** |
| Medium ambiguity | 101.658417 ms | 31.409185 ms | **3.2366×** | **1.4323×** |
| Dense ambiguity | 5496.152788 ms | 545.277400 ms | **10.0796×** | **2.3060×** |

The initial source build for 64 words costs **2.587290 ms**, **39.567890 ms** and **1838.136963 ms**, respectively. Medians use nine alternating pairs per arm with Python 3.13.5, exactly two CPU cores [0,1], hash seed 0. All **27 raw pairs** and first-use measurements are retained in the original XZ receipt and independently audited. **576/576** full ranking/score/order/source-edge/UTF-8-offset/DP-work comparisons match the frozen EXP018 exact source; 744 separate exhaustive Fraction cases exercise short fictional words. The frozen experiment reports **23/23 focused tests passing** for each of two hash seeds. A complete GitHub checkout was not tested in that run.

**Interpretation:** Savings combine avoiding lexical rescans and different bounded insertion; the experiment did not separately attribute each effect. Sparse first use is **4.57% slower**. The scorer is deliberately opt-in, not a default model change, and no data rights, real Swedish quality, generative bits-per-byte, pretrained model, or vLLM performance claim follows. Do not mix these measurements with EXP018, EXP019 or WSD003-L in a single ranked leaderboard without matched workloads.

## EXP021 — Genuine SentencePiece codec crossover (negative/mixed)

This entry measures the existing optional route-cache component with real SentencePiece C++ BPE/Unigram encoders, **trained only on authored synthetic data**. Unlike EXP019, no artificial SHA-256 callback inflation is used. [Pre-registered protocol](../experiments/real_codec_routing/PROTOCOL_021.md), [results](../experiments/real_codec_routing/RESULTS_021.md), [all 36 paired raw observations](../experiments/real_codec_routing/receipt_021.json), and [independent receipt auditor](../experiments/real_codec_routing/audit.py).

| Real codec; 313 synthetic words | Direct | Reuse | Ratio | Decision |
| --- | ---: | ---: | ---: | --- |
| BPE, four ranked depths | 18.906 ms | 18.690 ms | **1.012×** | Below 1.05× success gate |
| Unigram, four ranked depths | 17.210 ms | 18.040 ms | **0.954×** | Regressed |
| BPE, cold single route | 4.908 ms | 8.989 ms | **0.546×** | Regressed |
| Unigram, cold single route | 4.368 ms | 8.416 ms | **0.519×** | Regressed |

Two pinned CPU cores, Python 3.11.18, SentencePiece 0.2.1, nine alternating pairs per cell; the exact-checkout [GitHub run](https://github.com/Hugloss/tokenizer-engine/actions/runs/49300192246) passed 19/19 focused tests and independently audited the benchmark receipt. Physical codec calls fall 75% in repeated cases, yet there is **no qualified wall-time gain**. All lexical alternatives were dominated and no compound route was selected. No real Swedish segmentation, generative inference throughput, or LM accuracy was measured. **Keep the default router unchanged.**

**EXP021 replication (same frozen code, new paired observations):** three archived reruns [49300363437](../experiments/real_codec_routing/receipt_021.replay_49300363437.json), [49300644488](../experiments/real_codec_routing/receipt_021.replay_49300644488.json) and [49301154696](../experiments/real_codec_routing/receipt_021.replay_49301154696.json) also fail the 1.05× criterion. The four complete runs archive **144 paired observations**. All source/training-text hashes and route-output digests match; serialized SentencePiece model SHA-256s **differ**, so exact model-byte reproducibility is not claimed. A temporary inventory failure when EXP020 source was absent on the branch was repaired and rerun successfully.

## EXP022 — Avoid the unused first exact ranking before policy reuse

[Pre-registered protocol](../experiments/source_only_lexical/PROTOCOL_022.md), [completed clean-checkout results](../experiments/source_only_lexical/RESULTS_022.md), [original 27-pair receipt](../experiments/source_only_lexical/receipt_022.json), [separately preserved unplanned repeat](../experiments/source_only_lexical/receipt_022_repeat1.json), [independent original receipt auditor](../experiments/source_only_lexical/audit.py), [verification source pins](../experiments/source_only_lexical/VERIFICATION_022.json), [API guide](SOURCE_ONLY_LEXICAL.md). No EXP018/020 original code or receipts changed.

| Frozen fictional workload: 64 words × 3 policies | EXP020 cold: build ranked P0 source + rerank | EXP022 cold: build **source only** + rerank | Paired cold speedup | Unplanned second-run speedup |
| --- | ---: | ---: | ---: | ---: |
| Sparse | 5.286555 ms | 4.467705 ms | **1.1833×** | 1.1853× |
| Medium | 59.773430 ms | 31.473948 ms | **1.8991×** | 1.9287× |
| Dense ambiguity | 2283.530552 ms | 525.090583 ms | **4.3488×** | 4.5252× |

The original run has **nine interleaved timing pairs per arm**, exactly CPU affinity [0,1], Python 3.13.18, hash seed 0. Complete frozen input graphs and **576/576** policy results match both EXP020 and independently compiled EXP018 results, including exact dyadic scores, byte offsets and DP work counts. Clean-checkout focused tests passed under hash seeds 0/123 (5 API plus one full-grid test per seed). An independent receipt auditor then replayed the 27 original pairs and 576 rankings, with seven forgery-control tests passing for each seed.

Source-build-only observations were **1.974003→0.998548 ms** (sparse), **32.851965→4.033524 ms** (medium) and **1792.035897→15.475603 ms** (dense): **1.98×, 8.14× and 115.8×**. These are **single build observations, not medians** and exclude downstream reranking. All 27 extra paired timings from an unplanned complete second run are kept separately and never silently pooled with the preregistered primary nine-pair results. The primary raw receipt SHA-256 is `139f85b2e1e026cec4e95479e8902a0c2a083dfaf998c08b88131693ffce0a61`.

**Scope restriction:** This component optimization improves a synthetic **cold, multi-policy exact-reranking workload** by skipping an unused first top-k DP, not Swedish segmentation quality, trained BPE/Unigram, LM compression or inference. No negative cold regression appeared on the three tested arms; this is **not** a claim that one-shot or other lexicons always improve. Peak memory and full package suite are unmeasured. Keep EXP022 separate from EXP018's single-rank comparison and EXP019's codec-route cache numbers.

## EXP023 — Reuse complete exact routing decisions across depth consumers

[Pre-registered protocol](../experiments/compiled_route_depths/PROTOCOL_023.md), [complete results](../experiments/compiled_route_depths/RESULTS_023.md), [original 36-round raw receipt](../experiments/compiled_route_depths/receipt_023.json), [independent auditor](../experiments/compiled_route_depths/audit.py), and [API guide](COMPILED_ROUTE_DEPTHS.md).

| Actual codec, frozen 313 authored words | Direct | Existing session | EXP023 compiled | Direct / compiled | Result |
| --- | ---: | ---: | ---: | ---: | --- |
| BPE, 4 depths | 27.870 ms | 29.014 ms | 23.891 ms | **1.167×** | Repeated component gain |
| Unigram, 4 depths | 23.916 ms | 26.920 ms | 21.822 ms | **1.096×** | Repeated component gain |
| BPE, cold k3 | 7.358 ms | — | 14.385 ms | **0.511×** | **Regression** |
| Unigram, cold k3 | 6.217 ms | — | 12.948 ms | **0.480×** | **Regression** |

Actual SentencePiece C++ callbacks; models trained only on synthetic forms, not externally licensed Swedish data. Exactly two CPU cores, Python3.11.18, SentencePiece0.2.1, nine rotated paired/triplet rounds per cell. Public route/candidate parity **1,252/1,252** per codec; physical encoder calls **3,724→931** and decoder calls **1,252→313**. All selected whole-word paths, so this is routing **component latency** only; no lexical boundary accuracy, real compound token savings or LM gain. Compile only for repeated unchanged-word/codec consumers; no default modification.

**EXP023 additional original timing receipts:** [#49307487722](../experiments/compiled_route_depths/receipt_023.replay_49307487722.json), [#49307741167](../experiments/compiled_route_depths/receipt_023.replay_49307741167.json), [#49307863067](../experiments/compiled_route_depths/receipt_023.replay_49307863067.json), [#49307926179](../experiments/compiled_route_depths/receipt_023.replay_49307926179.json), [#49307961210](../experiments/compiled_route_depths/receipt_023.replay_49307961210.json). Across six completed runs, all 12 repeated-depth codec results pass the **>1.05×** gate, all 12 cold codec results regress, and 216 raw triplet/pair rounds (540 individual arm samples) are retained. The model's path-insensitive protobuf fingerprint matches per codec across runs; serialized raw hashes differ. Evidence is synthetic, opt-in and not natural-language or LM quality.

## WSD006 — Context-feature reuse across four independent consumers

**Component-only, separate from the real-Swedish prediction experiment.** This fixed authored synthetic study used 128 fictional context pairs × four consumers = **512 source pair comparisons**, Python 3.13.18, exactly two CPU affinity cores [0,1], hash seed 0, and **nine alternating timing pairs**. [Preregistered protocol](../experiments/swewic_context_baselines/PROTOCOL_WSD006.md), [complete results](../experiments/swewic_context_baselines/RESULTS_WSD006.md), [original 9-pair receipt](../experiments/swewic_context_baselines/receipt_reuse_WSD006.json), [independent auditor](../experiments/swewic_context_baselines/audit.py), [verification](../experiments/swewic_context_baselines/VERIFICATION_WSD006.json), [public API guide](CONTEXT_FEATURE_REUSE.md).

| 512 fictional pair feature comparisons | Median | Improvement vs original |
| --- | ---: | ---: |
| Recompute original source-derived features for all four consumers | **9.806662 ms** | Reference |
| Prepare once and explicitly reuse for four consumers, **source build included** | **4.204857 ms** | **2.3322×** |
| Warm repeated compares, **source build excluded** | **2.410949 ms** | **4.0676×** |

A separately observed **single initial source preparation** took **1.708629 ms** (one sample, not a median). No unfavorable arm was observed in this fixed repeated workload, **but one-shot and smaller inputs were not compared**, and peak heap/real-Swedish end-to-end inference cost remain unmeasured. The public immutable `PreparedMentionContext` and `compare_prepared_contexts` expose the fully derived evidence to consumers; there is no hidden global cache. Original raw receipt SHA-256 `c0f100106e512e5d50855326ef354b6a1668f16716741b157aa386bb8f94214e`, all nine source timings independently audited.

**Do not interpret the component speedup as a model improvement:** WSD006's separately measured **real Swedish** clean-test pairwise logistic accuracy was **538/999 (53.85%)** versus always-same **500/999 (50.05%)**, with **exact paired p=0.1145561** (not significant at 0.05). No newly trained generative tokenizer, per-mention sense-ID model, Swedish compound-segmentation result or source/domain-disjoint evaluation has been established.

## EXP024 — Actual accepted BPE compound routes, with complete cold latency

This measures the *same* original EXP012 synthetic 122/98/93 word fixture, six actual SentencePiece BPE/Unigram raw/hybrid models, [preregistered protocol](../experiments/competitive_codec_routes/PROTOCOL_024.md), [complete results](../experiments/competitive_codec_routes/RESULTS_024.md), [full original lossless XZ receipt](../experiments/competitive_codec_routes/receipt_024.json.xz) and [independent auditor](../experiments/competitive_codec_routes/audit.py). No model promoted. The explicit k1 public router accepts **3–4 BPE compound candidates** and exactly reproduces EXP012's adaptive token totals; k16 adds **zero** savings on all six models. Unigram has zero accepted routes and unequal actual raw/hybrid vocabulary allocations.

| Actual codec / synthetic test (93 words) | Whole tokens | Safe routed tokens | Actual accepted | Full one-shot vs codec-only cost | Prepared 4-depth compiled gain |
| --- | ---: | ---: | ---: | ---: | ---: |
| BPE384 raw | 215 | 211 | 4 | 12.95× slower | **1.484×** |
| BPE384 hybrid | 222 | 218 | 4 | 14.36× slower | **1.547×** |
| BPE512 raw | 198 | 194 | 4 | 12.92× slower | **1.531×** |
| BPE512 hybrid | 194 | 191 | 3 | 13.11× slower | **1.579×** |
| Unigram512 raw (379 pieces) | 338 | 338 | 0 | 15.41× slower | **1.522×** |
| Unigram512 hybrid (371 pieces) | 336 | 336 | 0 | 15.52× slower | **1.509×** |

Benchmark exactly 2 CPUs and 9 alternating pairs per model×mode: **108 complete timing pairs**, 1,146 per-word model observations, 4,584 compiled/direct-depth parity checks. Initial lexical work is included in one-shot cost but excluded equally from both pre-prepared four-depth arms. This is an experimental **engineering tradeoff** and historical synthetic token-count replay, not real Swedish morphology, validated semantics, throughput at vLLM scale or causal LM bits-per-byte.

## EXP025 — Existing one-shot shallow route avoids eager snapshot construction

[Pre-run protocol](../experiments/one_shot_routes/PROTOCOL_025.md), [full original results](../experiments/one_shot_routes/RESULTS_025.md), [complete lossless XZ receipt](../experiments/one_shot_routes/receipt_025.json.xz), [independent auditor](../experiments/one_shot_routes/audit.py) and [usage guide](ONE_SHOT_ROUTE_COST.md). This measures an existing public one-shot API, not a new decoder/LM improvement or an optimization in a production default.

| Actual SentencePiece model, synthetic 93 words | Direct `route_word(k1)` | Eager `snapshot16+k1` | Eager / direct | Direct vs ordinary codec-only |
| --- | ---: | ---: | ---: | ---: |
| BPE512 raw | 5.654 ms | 6.628 ms | **1.172×** | 13.63× slower |
| BPE512 hybrid | 5.685 ms | 6.721 ms | **1.182×** | 13.69× slower |
| Unigram512 raw (379 pieces) | 5.574 ms | 6.614 ms | **1.187×** | 16.50× slower |
| Unigram512 hybrid (371 pieces) | 9.188 ms | 10.976 ms | **1.195×** | 16.46× slower |

Both k1 and k3 public direct routes match **all 744 full prepared-route comparisons** across four models. Nine rotated five-arm rounds per model (**36 complete rounds, 180 individual timed arm samples**) use 2 CPU cores and include ordinary codec-only as a distinct cheaper function. Synthetic fixture reproduced EXP012 tokens. **EXP026 source correction:** public `route_word(k1/k3)` calls `decide`, which always internally invokes a full `analyze(top_k=16)`; the observed speedup avoids eager snapshot hashing/full-evidence validation rather than skipping the DP's 16-beam. A *direct* `analyze(k1)` remains a separate narrower DP with potentially different high-ambiguity ties. No real Swedish, causal LM or vLLM throughput proof; do **not** make routing mandatory.

## EXP026 — Eager lexical log-weight reuse rejected (negative benchmark)

**Original full raw evidence:** [protocol](../experiments/lexeme_weight_reuse/PROTOCOL_026.md), [results](../experiments/lexeme_weight_reuse/RESULTS_026.md), [first 90-sample receipt](../experiments/lexeme_weight_reuse/receipt_026_initial.json), [second 90-sample receipt](../experiments/lexeme_weight_reuse/receipt_026_pickle_fixed.json) and [independent receipt auditor](../experiments/lexeme_weight_reuse/audit.py). This measures original `CompoundTokenizer` DP source against eager constructor-time caching of `math.log1p(frequency)`, with exactly two CPU cores, Python 3.11.18, hash seed 0, nine paired rounds/workload and **2,192 exact-output comparisons** across both successful runs. The intermediate failed assertion run is recorded separately in results.

| Fictional component workload | First run baseline/new | Second run baseline/new | Outcome |
| --- | ---: | ---: | --- |
| Sparse `decide` | 1.036× | 1.010× | Below 1.05× threshold |
| Dense ambiguous `decide` | 1.012× | 1.008× | Below threshold |
| Unicode `analyze` | 1.011× | 1.013× | Below threshold |
| Unknown-word `decide` | 1.001× | 1.003× | No measurable gain |
| Cold tokenizer construction | **0.898×** | **0.908×** | Regression |

**Decision: DO NOT PROMOTE the eager cache.** The final default DP and original lexical scores remain unchanged; only `lexeme_log_weights`, a **lazy, explicitly requested and caller-visible** scoring-evidence view, is added without default constructor overhead. No real corpus, SentencePiece latency, generative loss, classifier or vLLM result is implied.

## EXP027 — Opt-in exact bounded-key lexical ranking, 6× dense component win

[Predeclared original protocol](../experiments/bounded_ranking_buckets/PROTOCOL_027.md),
[followup amendment](../experiments/bounded_ranking_buckets/AMENDMENT_027_01.md),
[complete results](../experiments/bounded_ranking_buckets/RESULTS_027.md),
[default-deployment failure receipt](../experiments/bounded_ranking_buckets/receipt_027_default_candidate.json),
[explicit opt-in receipt](../experiments/bounded_ranking_buckets/receipt_027_opt_in.json),
[independent original-source auditor](../experiments/bounded_ranking_buckets/audit.py)
and [consumer API](BOUNDED_RANKING_BUCKETS.md). Original `CompoundTokenizer`
default analyzer stays exactly at the parent commit; the explicit
`BoundedCompoundTokenizer` subclass owns the bounded sorted candidate path
algorithm with unchanged binary64 scoring and stable tie rank.

| Synthetic workload | Default candidate vs original | Opt-in subclass vs original | Decision |
| --- | ---: | ---: | --- |
| Sparse decisions | **0.965×** | **0.947×** | Regression, default rejected |
| Dense ambiguous decisions | **6.086×** | **6.072×** | Reproducible **opt-in** 6× |
| Unicode analyses | **0.945×** | **0.940×** | Regression |
| Unknown-word decisions | **0.968×** | **0.970×** | Regression |
| Cold tokenizer construction | **0.988×** | **1.001×** | Neutral |

Each exact checkout ran 45 alternating paired rounds (90 individual
samples), with 2 CPU affinity cores, Python 3.11.18, frozen authored fixture
and 1,096 complete analyzed/decision output comparisons. **The preregistered
default promotion was rejected** because sparse and unknown regressions
exceeded 3%. The amended opt-in uses no hidden global cache, and all
negative evidence is kept. Synthetic lexical DP timings do not establish
real Swedish compound accuracy, vLLM throughput or causal LM loss.

## EXP028 — One lexical scan with explicit adaptive ranking (negative mixed guard)

See [frozen protocol](../experiments/adaptive_compound_ranking/PROTOCOL_028.md),
[post-failure amendment](../experiments/adaptive_compound_ranking/AMENDMENT_028_01.md),
[all original results](../experiments/adaptive_compound_ranking/RESULTS_028.md),
[initial receipt](../experiments/adaptive_compound_ranking/receipt_028_initial.json),
[unplanned same-source replay](../experiments/adaptive_compound_ranking/receipt_028_unplanned_replication.json),
[amended source receipt](../experiments/adaptive_compound_ranking/receipt_028_empty_fastpath.json),
[independent source/timing auditor](../experiments/adaptive_compound_ranking/audit.py)
and [public reuse adapter](ADAPTIVE_COMPOUND_RANKING.md).

| Original authored workload | Initial strategy | Same-source replay | Amended graph shortcut |
| --- | ---: | ---: | ---: |
| Dense ambiguous lexical decisions | **6.078×** | **5.929×** | **5.632×** |
| Sparse lexical decisions | 0.911× | 0.917× | 0.913× |
| Unicode analyses | 0.921× | 0.917× | 0.911× |
| Unknown-word decisions | 0.886× | 0.887× | **1.344×** |
| Cold tokenizer construction | 0.993× | 1.002× | 0.994× |

All numbers are original median divided by adaptive median, not a
model-level performance comparison. Source-pinned exact GitHub checkouts on
**two CPU affinity cores**, Python 3.11.18, hash seed 0, same previously
frozen EXP026/027 fictional fixture. **135 original arm observations per
run**, 405 total, and **2,192 complete public output comparisons per run**,
6,576 total, with every saved source SHA and raw timing independently
audited. All three archived runs **failed the prespecified 3% sparse/Unicode
guard**, so neither variant replaces normal `CompoundTokenizer`. The
amended no-edge shortcut improves a specific unknown-word control but does
not fix other regressions.

`prepare_adaptive_compound` additionally derives the standard
`CompoundSnapshot` and original collision-safe `CompoundDecision` from
one lexical scan, exposing immutable `AdaptiveAnalysisEvidence` to other
consumers. Its **one-scan property is a correctness/operation-count test**,
not a measured production latency or ML quality claim. Retain all negative
comparisons; a separate per-bucket saturation experiment is warranted.

## EXP029 — Reuse one immutable binary case-ID/gold cohort across multiple predictors

**Component-only, synthetic source**. This opt-in index caches *caller-visible original gold labels and canonical case-ID ordering once*, then builds exact original WSD007 public evaluation snapshots from each model's prediction stream. Its purpose is avoiding repeat source parsing, ID sorting and gold SHA-256 construction—not training a Swedish model.

| Fixed authored cohort: 999 cases | Original repeated preparation | Source compiled once **cold**, full cost | Cold speedup | Already compiled **warm** speedup |
| --- | ---: | ---: | ---: | ---: |
| **1 model** | 1.084906 ms | 2.081629 ms | **0.521× regression** | 1.852× |
| 4 models | 4.299074 ms | 3.868922 ms | **1.111×** | 1.839× |
| 8 models | 8.767125 ms | 6.319960 ms | **1.387×** | 1.863× |
| 16 models | 17.166571 ms | 11.077711 ms | **1.550×** | 1.835× |

Original run: Python 3.13.18, CPU affinity exactly [0,1], hash seed 0, **nine alternating timing pairs per width**, and complete source/ID/decision SHA and exact binary pairwise output parity before timing. Source preparation cost is fully charged to each **cold** batch. Two additional initial operations were timed as single observations, **not medians**. On this fictional fixture the predeclared cold ≥1.05× gate passed at 4/8/16 models but failed for one.

**Three unplanned additional full runs** preserve every original regression: [49325812193](../experiments/binary_gold_reuse/receipt_029.replay_49325812193.json), [49326324475](../experiments/binary_gold_reuse/receipt_029.replay_49326324475.json) and [49326379830](../experiments/binary_gold_reuse/receipt_029.replay_49326379830.json). Along with the [primary original receipt](../experiments/binary_gold_reuse/receipt_029.json), they preserve **144 complete paired rounds and 432 wall-time timing samples** with **no selected-run pooling**. Their cold results span 0.450–0.521× at one model (**regression**) and 1.519–1.550× at 16 models (positive only for repeated use). The source/observation checksums are pinned in [RECEIPTS_029.json](../experiments/binary_gold_reuse/RECEIPTS_029.json).

[Precommitted protocol](../experiments/binary_gold_reuse/PROTOCOL_029.md), [complete results and negative evidence](../experiments/binary_gold_reuse/RESULTS_029.md), [independent receipt and source auditor](../experiments/binary_gold_reuse/audit.py), [all-repeat corruption controls](../experiments/binary_gold_reuse/test_replays.py), [public API guide](BINARY_GOLD_COHORT_REUSE.md). The original WSD007 public preparation and paired comparison code remain unchanged; this extension has **no real Swedish accuracy, generative tokenizer, source-disjoint semantics, pretrained model, vLLM throughput or peak Python memory claim**. **Do not force compiled preparation onto one-shot requests.**

## EXP030 — Local streaming promotion: failed original guard, passed separate amendment

[Original precommitted protocol](../experiments/streaming_bucket_promotion/PROTOCOL_030.md),
[pre-timing fixture amendment](../experiments/streaming_bucket_promotion/AMENDMENT_030_01.md),
[pre-amended-run four-path protocol](../experiments/streaming_bucket_promotion/AMENDMENT_030_02.md),
[complete raw results](../experiments/streaming_bucket_promotion/RESULTS_030.md),
[189-sample first receipt](../experiments/streaming_bucket_promotion/receipt_030_initial.json),
[216-sample amended receipt](../experiments/streaming_bucket_promotion/receipt_030_early_promotion.json),
[independent original-source auditor](../experiments/streaming_bucket_promotion/audit.py)
and [consumer API](STREAMING_BUCKET_PROMOTION.md).

| Authored lexical component workload | Original 8-path vs default | Separate 4-path vs default | 4-path vs bounded |
| --- | ---: | ---: | ---: |
| Dense ambiguity | **5.013×** | **5.612×** | **0.920×** |
| Sparse | 1.053× | 1.059× | 1.114× |
| Unicode | 1.071× | 1.061× | 1.110× |
| Unknown words | 1.572× | 1.591× | 1.643× |
| Medium ambiguity | 1.076× | 1.166× | 0.868× |
| Shallow k1 | 1.095× | 1.092× | 1.139× |
| Cold construction | 1.003× | 1.006× | 1.014× |
| Independent post-amendment fictional overlap | Not included | 1.113× | 1.008× |

The first **predeclared dense-relative 90% guard failed** (only 81.4%
of bounded-only speed). The separately preregistered second variant
**passed** that guard (92.0%) and passed its >=0.97× non-regression
controls, including the new fictional holdout. Both runs use exact
original/default and EXP027 bounded source Git hashes, two CPU cores,
Python 3.11.18, hash seed 0, nine rotated three-arm rounds per workload,
**405 raw original timing samples and 7,776 complete public outputs**.
Original 5-workload identity unchanged. This is a task-neutral CPU
component observation, **not** training, real Swedish segmentation or
generative-model performance. Default analyzer unchanged and opt-in
does not permit a source-data rights assumption.

## EXP031 — Original complete snapshot plus source diagnostics, compiled once

[Source-pinned protocol](../experiments/prepared_lexical_reuse/PROTOCOL_031.md),
[full original results](../experiments/prepared_lexical_reuse/RESULTS_031.md),
[complete 108-sample receipt](../experiments/prepared_lexical_reuse/receipt_031.json),
[independent receipt auditor](../experiments/prepared_lexical_reuse/audit.py)
and [consumer API](PREPARED_LEXICAL_REUSE.md).

| Equal-functionality lexical evidence workload | Two-pass complete | One-pass complete | Two-pass / one-pass | Original source calls |
| --- | ---: | ---: | ---: | ---: |
| Sparse fictional forms | 3.257 ms | 2.031 ms | **1.604×** | 322→161 |
| Dense fictional forms | 32.028 ms | 16.198 ms | **1.977×** | 96→48 |
| Unicode fictional forms | 2.520 ms | 1.554 ms | **1.621×** | 238→119 |
| Unknown fictional forms | 0.868 ms | 0.629 ms | **1.380×** | 256→128 |

The **third one-pass original snapshot-only control** does not provide
source-work diagnostics and is intentionally less functional. It is
cheaper than the new API for sparse/Unicode/unknown, and nearly equal
for dense. Do **not** claim a matched-functionality speedup over it.
The full two-pass comparison saves **456 actual source-position callbacks**
and preserves **440 exact complete original snapshot/depth-slice
equalities**. Nine rotated 3-arm rounds per cohort on two CPU cores,
Python 3.11.18, hash seed0, historical fictional source fixture pinned.
All raw observations and negative control arms retained.

The public snapshot-from-analyses factory cannot prove an externally
forged ranked tuple came from a particular tokenizer without rescanning,
so callers must pass trusted full-width results. No real Swedish
morphology, trained tokenizer, generative inference, task classification
or causal LM quality is implied. Original default and ranking algorithms
are unchanged.

## EXP040 — Original UTF-8 byte coordinates from ordinal widths

[Predeclared first exact-checkout protocol](../experiments/ordinal_utf8_offsets/PROTOCOL_040.md),
[full two-seed results and limits](../experiments/ordinal_utf8_offsets/RESULTS_040.md),
[all original 144 timing values](../experiments/ordinal_utf8_offsets/receipt_040.json),
[independent checksum/corruption auditor](../experiments/ordinal_utf8_offsets/audit.py)
and [standalone component entry](COMPONENT_BENCHMARK_EXP040.md).

| Complete authored document construction | Hashseed 0 | Hashseed 123 |
| --- | ---: | ---: |
| ASCII | **1.0882×** | **1.0920×** |
| Swedish | **1.1640×** | **1.1601×** |
| Multibyte-heavy | **1.0753×** | **1.1294×** |
| Mixed | **1.1329×** | **1.1200×** |

All eight source-controlled two-core Python 3.11.18 original
cohort×seed ratios passed the frozen strict **>1.05×** performance
gate. The separate pre-renumber run is preserved but not pooled; the
original EXP038 multibyte **failure** remains a distinct experiment
with a different algorithm. This is only exact document construction
work, not improved word sense selection, segmentation or LM inference.
The experiment branch initially retains the original public default.

## EXP047 — Full constructor short-to-long source crossover

[Independent preregistration](../experiments/source_offset_crossover/PROTOCOL_047.md),
[full original results](../experiments/source_offset_crossover/RESULTS_047.md),
[original raw two-seed receipts](../experiments/source_offset_crossover/receipt_047.json),
[independent checksum/corruption auditor](../experiments/source_offset_crossover/audit.py)
and [standalone component entry](COMPONENT_BENCHMARK_EXP047.md).

| Original complete source class | Hashseed 0 old/ordinal | Hashseed 123 old/ordinal |
| --- | ---: | ---: |
| Empty | 1.0177× | 1.0014× |
| Single word | 1.0070× | 1.0177× |
| Short Swedish | 1.0745× | 1.0685× |
| Short multibyte | 1.0680× | 1.0741× |
| Medium ASCII | 1.1262× | 1.1023× |
| Medium Unicode | 1.1244× | 1.1355× |
| Long ASCII | 1.1167× | 1.1143× |
| Long Unicode | 1.1239× | 1.1004× |

All **16/16** frozen length-stratified two-core, Python 3.11.18
no-regression/performance gates passed; **288** original full-loop
timings archived. Empty and single-word ratios are near neutral.
New source classes are **synthetic** and repeated within each timed
round, not a true cold-new-input production sample. Default source
constructor and prior EXP040/EXP038 receipts remain unchanged on this
research branch. No source rights, real Swedish sense accuracy,
tokenizer training, memory or LLM-inference improvement is established.
