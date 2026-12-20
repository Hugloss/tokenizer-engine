# tokenizer-engine

**Experimental, independently installable tokenization and neural segmentation primitives.** Python 3.11+. The core reversible UTF-8 byte codec has no third-party dependencies; PyTorch is optional for learned pooling.

This is the public, reusable owner of tokenizer algorithms extracted from `Hugloss/classification-engine` research PR #1458. The package does **not** import classification-engine, know classification labels, or include proprietary datasets or trained model weights. Classification-engine remains a downstream consumer for its own experimental classification tasks and evaluations.

## Install and use

```bash
python -m pip install .
# For neural segmentation, install the optional extra:
python -m pip install '.[neural]'
```

```python
from tokenizer_engine import encode_utf8, decode_utf8

item = encode_utf8("räksmörgås 🐎")
assert decode_utf8(item.ids) == "räksmörgås 🐎"
assert item.codepoint_byte_offsets[-1] == len(item.ids)
```

Byte IDs are 0–255 (including NUL=0). Consumers using a padded neural embedding must shift byte IDs by one and reserve embedding ID 0 for padding. Offset units are UTF-8 bytes versus Unicode code points; grapheme clusters are not currently exposed. No normalization is performed; strict UTF-8 is lossless for valid Unicode scalar strings.

```python
from tokenizer_engine.neural import segment_pool, segmentation_nll

result = segment_pool(features, prefix_mask, gap_logits,
                      allowed_counts=(1, 2, 3, 4), decode=True)
pooled = result.pooled
count_probs = result.count_probs
boundary_probs = result.boundary_probs
teacher_loss = segmentation_nll(result, construction_boundary_mask)
```

The routing model uses an additive gap score with a combinatorially corrected prior over allowed segment counts. It computes exact count and boundary marginals, and expected first/last segment means without enumerating all partitions. The learned **pooled vectors are not a discrete learned-vocabulary tokenizer** and cannot be decoded into text. The UTF-8 codec *is* reversible. No generative, causal, real-Swedish or production-performance claim is made from the synthetic experiments.

## Additional reusable experimental methods

`tokenizer_engine.legacy_pooling` now owns the extracted `segment_weights`, `candidate_means`, and `pool` functions from the older two-part research baselines. Their behavior, including straight-through hard routing and fixed global fusion, remains available for explicitly requested compatibility comparisons. **Legacy pooling assumes contextual features are already zero at padding positions**; unlike the new variable-count engine, it does not independently mask padded feature values. For new segmentation studies, prefer the variable-count `segment_pool` API.

`tokenizer_engine.encoder.ResidualSequenceEncoder` exposes the research character/byte embedding + residual convolution backbone without importing classification labels or a task-specific head. Existing frozen experiment model classes are retained only for source-faithful historical replay; new models should compose reusable encoders from this repository.

Both modules require the optional PyTorch dependency; they are not loaded by importing `tokenizer_engine` itself. These encoders are noncausal and are not pretrained tokenizers.

## Component representations (EXP005 research)

The opt-in `tokenizer_engine.components` module provides two task-neutral primitives:

- `pool_components(features, mask, boundaries, max_components=4)` returns mean features for **every** externally supplied observed contiguous component, their lengths, validity mask and counts. Its outputs are differentiable with respect to input features, not observed boundary decisions.
- `paired_component_contrastive(left, right, temperature=0.2)` returns symmetric InfoNCE for independently reviewed training-only same-component pairs in different contexts. A pair batch must use distinct component identities across rows; the function cannot verify semantic equivalence, identities or dataset splits by itself.

Unlike probabilistic `segment_pool`, this operation does **not** infer a boundary; research experiments can supply oracle construction boundaries, and real consumers must provide or learn their own. This is not a discrete learned-vocabulary or causal generative tokenizer.

[Experiment 005 protocol](experiments/component_semantics/PROTOCOL_005.md) and [completed synthetic results](experiments/component_semantics/RESULTS_005.md) compare global, first/last and all-component representations plus positive/shuffled component supervision. All models saturate the easy cued both-unseen holdout; the opaque holdout does not show semantic generalization. The experiment is **negative evidence**, not a model release.

[Experiment 006](experiments/interior_identifiability/RESULTS_006.md) tests a deliberately interior-dependent *synthetic* target: all-component slots retain the diagnostic cue while endpoint-only slots cannot; the char TF-IDF reference still reaches 100%, and one-codepoint boundary errors degrade the all-slot model. It does not demonstrate a better language-model tokenizer or real Swedish compound segmentation.

[Experiment 007](experiments/learned_boundaries/RESULTS_007.md) replaces the synthetic fixture's test-time oracle boundaries with a training-only character-gap predictor. The fixed decoder reaches 95.77% held-out boundary F1 and 97.22% downstream classification (the no-boundary character TF-IDF reference still reaches 100%). These are noncausal, authored-pseudoword diagnostics, not evidence of real Swedish or generative-tokenizer improvement.

## Reversible compound analyzer (EXP008 research)

The opt-in, standard-library-only `tokenizer_engine.compounds` module supplies a caller-lexicon-driven, **reversible** compound lattice for direct concatenation, productive **-s-** linking, and optional final-`e` deletion plus `-s-`. It exposes exact Unicode/UTF-8 surface offsets, lexeme hypotheses, top-k analyses, and a conservative unknown fallback. The input dictionary and frequency weights must be supplied by the consumer and are **not embedded in the package**.

```python
from tokenizer_engine.compounds import CompoundTokenizer

splitter = CompoundTokenizer({"skog": 20, "väg": 20, "arbete": 20, "plats": 20})
analysis = splitter.analyze("skogsväg")[0]
assert [p.surface for p in analysis.pieces] == ["skogs", "väg"]
assert [p.lexeme for p in analysis.pieces] == ["skog", "väg"]
assert analysis.byte_boundaries == (5,)
assert analysis.verify_round_trip()
```

[EXP008 complete synthetic results](experiments/compound_lattice/RESULTS_008.md) show how allowing linking morphology increases authored held-out exact segmentation from 47/93 to 93/93; this is **not evidence of better real Swedish segmentation or generative tokenization**, and false-positive safety remains unqualified.

[EXP009 ambiguity controls](experiments/compound_ambiguity/RESULTS_009.md) add opt-in `CompoundTokenizer.decide(word)`. If a known complete word also has a possible multi-component analysis, `decision.abstained` is true and `decision.safe` retains the unsplit reversible surface, while `decision.suggested`, `decision.alternatives`, `decision.whole_word`, and `decision.competing_compound` expose the unmodified competing analyses. On the constructed 104-word holdout this avoids forced false-simplex splits (24→0) **but also loses 24 legitimate known-compound splits**; overall exact segmentation stays 80/104. This is a conservative decision policy, not semantic disambiguation or improved generative-tokenizer accuracy.

## BPE and Unigram compound-marker experiment (EXP010)

[Experiment 010](experiments/sentencepiece_compounds/RESULTS_010.md) is a completed eight-fit comparison of SentencePiece BPE and Unigram with and without **predicted** lexical compound boundary markers on synthetic held-out compounds. The marker-aware variants consistently **increased token count** (by 64–86%) when markers were counted fairly, despite accurate UTF-8 round trips. Model vocabulary caps and actual sizes, archived negative controls, and independent receipt audit are preserved. SentencePiece is strictly an optional research dependency; the package root remains standard-library-only. This is **negative evidence**, not a generative tokenizer quality gain.

## Marker-free compound subword experiment (EXP011)

[EXP011 completed results](experiments/marker_free_compounds/RESULTS_011.md) compare *actual* SentencePiece BPE/Unigram token counts when models train on complete forms versus independently segmented constituent surfaces **without a boundary-marker token**. At inference, concatenated component ID streams decode back to the original UTF-8 bytes **without side information**. A within-model BPE control saved 5–6 held-out tokens, but the **separately component-trained** models used **more total tokens** than ordinary whole-word-trained baselines (BPE +8.8–16.7%; Unigram +88.5%). The complete negative result and 2,292 per-word observations are archived. These synthetic tests do **not** show a better generative tokenizer or causal language-model bits-per-byte.

## Hybrid compound BPE/Unigram (EXP012 experimental)

[EXP012 results](experiments/hybrid_compounds/RESULTS_012.md) measure a frozen hybrid SentencePiece training corpus (half whole words, half independently segmented lexical constituents) with a deterministic **marker-free minimum-token inference route**. At a requested and realized 512-piece BPE vocabulary, the 93-word authored holdout used **191 instead of 198 tokens (−3.54%)**, with exact UTF-8 round trips; **BPE384 regressed (215→218)** and Unigram's tiny gains had **unequal realized vocabulary sizes**. This is a *small synthetic token-efficiency observation*, not evidence of improved causal language-model loss, real Swedish semantics or production performance. Adaptive inference also costs two encodings plus lexical segmentation; no speedup is claimed. Source, all negative controls and 4,584 original per-word observations are preserved. SentencePiece remains an optional experiment dependency.

## Reusable compound analysis → reversible token IDs (EXP014–017)

For multiple consumers of the same word, call `tokenizer_engine.compound_snapshot.prepare_compound(splitter, word)` **once**, then pass each `snapshot.decision_top_k(k)` to `tokenizer_engine.compound_routing.route_decision(decision, encode, decode)`. The original exact-codepoint/UTF-8 surface evidence, conservative known-word abstention and decoded-byte verified token streams remain inspectable. Neither module depends on classification-engine or imports SentencePiece/PyTorch on package import.

See the [end-to-end consumer workflow](docs/COMPOUND_WORKFLOW.md), [EXP016 repeated-ranking evidence](experiments/compound_snapshots/RESULTS_016.md), [EXP017 integration controls](experiments/compound_workflow/RESULTS_017.md) and [resolved EXP012/EXP014 receipt correction](experiments/compound_multiroute/RECONCILIATION_014_02.md). EXP014 found **no incremental token savings from top-8 over top-1** on its small constructed cohort; repeated derived analyses should be reused only when multiple consumers need them. None of these synthetic findings establishes better Swedish semantics, causal LM loss or production speed.

## Explicit same-codec route reuse (EXP019 tradeoff)

For **repeated route requests on one unchanged word and one deterministic reversible codec**, the opt-in standard-library `tokenizer_engine.route_session.RouteReuseSession` caches validated encoded surfaces and successfully reconstructed ID streams across calls without rescanning the lexical analyzer. Read-only `encoded_surfaces`, `decoded_ids` and frozen `stats` expose the derived evidence, physical callback cost and cache hits. The original `route_decision()` still runs all routing safety checks; its per-call result and counters remain unchanged. No cache crosses a word/codec/model version and caller-controlled entry/ID/text-byte caps bound stored evidence.

**Do not enable by default.** The [exact-source, two-core EXP019 benchmark](experiments/route_session/RESULTS_019.md) reduced physical encoder/decoder calls **75%** across four ranks; its artificially CPU-expensive deterministic codec improved **2.269×**, but cheap repeated routing **regressed to 0.853×** and one-off cold use **regressed to 0.577×**. Full raw timing pairs and original negative cases are retained. The [public workflow](docs/COMPOUND_WORKFLOW.md) shows a safe scoped integration. This is component-only work reuse, **not** a new trained/generative tokenizer or semantic-quality improvement.

## EXP021 — Real SentencePiece route-session crossover (measured tradeoff)

[Real-codec benchmark EXP021](experiments/real_codec_routing/RESULTS_021.md) tested existing route reuse against actual SentencePiece 0.2.1 BPE and Unigram models trained **only on authored synthetic forms**, with nine paired timings on two CPU cores per case. Cache hits reduced physical codec calls 75% at four repeated depths, but BPE routing improved just **1.012×** (below the frozen success threshold), Unigram regressed **0.954×**, and both cold single-use controls regressed to **0.546×/0.519×**. All candidate compound routes were dominated. This does **not** establish better real Swedish segmentation or model inference, and does **not** change the default router.

## Verify

```bash
python -m unittest discover -s tests -v
```

The optional neural tests require PyTorch. The tests include independent exhaustive enumeration, gradient checks, padding invariance, and strict Unicode round trips. Model research and evaluation datasets are not included in this library package.

### Offline development

After local dependency setup, use this focused loop for EXP005. It runs the
fixture, model, input-integrity and archive-handling tests on the working tree.
It needs no account, download, fitted model or original receipt.

```bash
python -B tools/verify_experiments.py --profile development --study component_semantics --run
```

Omit `--study component_semantics` to run the development profile across all
studies. The only omitted module is the EXP005 historical receipt audit.
The runner labels this plan `component_semantics@development` and reports that
historical qualification did not run. Failures, skips, timeouts and empty
runs still return nonzero. Other studies retain the replay requirements below.

### Historical EXP005 qualification

If the [original handoff](experiments/component_semantics/receipts/README.md)
is available, point the history-only command at a single local archive.

```bash
EXP005_ARCHIVE=/path/to/exp005.tar.xz python -B tools/verify_experiments.py --profile exp005-history --run
```

The audit checks the archive SHA-256, stages only the 32 indexed JSON files
in a temporary directory, verifies each SHA-256 and runs the existing grid
and corruption tests. If the original files are already unpacked under
`experiments/component_semantics/receipts/`, leave `EXP005_ARCHIVE` unset.
Supplying both sources is an error. Missing or invalid evidence blocks
qualification. Never regenerate receipts to fill historical gaps.

### Full research verification (default)

Use a full Git checkout with the original history. Run from the repository root.
The research suites have optional dependencies including NumPy, CPU PyTorch,
scikit-learn, SentencePiece 0.2.1 and protobuf. The package import stays
standard-library-only.

```bash
python -B tools/research_ledger.py
python -B tools/verify_experiments.py
python -B -m unittest discover -s tools -v
python -B tools/verify_experiments.py --run --timeout 600 --output /tmp/tokenizer-replay.json
```

The planner lists the source revision for each replay. It runs historical
audits in temporary directories using [fixed local Git commits](tools/frozen_replay.py).
Keep tracked sources, docs, tests and experiments clean. Missing history,
changed evidence and failed checks block qualification. Use `--study NAME` to
select one directory. Its `@current` and `@public` plans exercise today's code
separately. For example, EXP022 predates the atomic-work counter. Its historical
grid checks complete equality, while the current package tests check the
different work counts for fresh and reused scores.

EXP060 and EXP061 require exact EXP059 checkpoint reconstruction. Use Python
3.12.16 and NumPy 2.3.5. If native CPU dispatch produces different floats,
an explicit [Intel SDE](https://www.intel.com/content/www/us/en/download/684897/intel-software-development-emulator.html)
path selects Skylake-X emulation for those two studies only. The runner never
downloads the emulator or retries a failure with different settings.

```bash
python -B tools/verify_experiments.py --run --timeout 600 --skx-emulator /path/to/sde64
```

Use a new output file for every receipt. The full command exits nonzero for
any partial suite, including when the [external EXP005 receipts](experiments/component_semantics/receipts/README.md)
are absent. A replay does not grant data rights or establish a speedup.

## Project ownership and provenance

The original source modules and tests are migrated **without modifications** from the independent subpackage in the classification-engine research branch. See [the extraction manifest](docs/EXTRACTION.md) for the frozen source commit and per-file Git blob IDs. Historical classifications, sources, synthetic datasets, and benchmark receipts remain with their experiment owner; do not infer model improvements from passing package tests.

The active public package source lives under `src/tokenizer_engine`. Python import name: `tokenizer_engine`; distribution name: `hugloss-tokenizer-engine` (current prerelease `0.1.0.dev0`). No PyPI release has been published by this migration.

Licensed under Apache-2.0; see [LICENSE](LICENSE).

## Exact compound policy reranking (EXP020)

For several score policies on one lexical source, `tokenizer_engine.policy_lattice_rerank` reuses immutable EXP018 lexical edges and their exact binary64 score contributions instead of repeating source scans. The numerical policy is explicit and the original scorer remains unchanged. See the [API guide](docs/POLICY_LATTICE_RERANKING.md) and [component benchmark ledger](docs/COMPONENT_BENCHMARKS.md). The archived synthetic study reports 576/576 reference-equal rankings, 1.63–10.08× warm component improvements across its three artificial workloads and a **4.57% sparse first-use regression** when compilation is included. This does not demonstrate improved language-model quality or Swedish understanding.

## Source-only exact compound evidence (EXP022)

When downstream consumers will evaluate multiple numerical policies on a word's immutable lexical evidence, `tokenizer_engine.lexical_source` avoids EXP020's **unused initial top-k ranking**. It exposes `CompiledLexicalSource`, `compile_compound_lexical_source()` and `rerank_lexical_source()` without modifying historical EXP018/020 implementations. See the [API guide](docs/SOURCE_ONLY_LEXICAL.md) and [fully qualified fictional benchmark](experiments/source_only_lexical/RESULTS_022.md). The measured cold **source-build plus three-policy** component speedups are 1.18×, 1.90× and 4.35× on its three authored workloads, with all original and unplanned repeat timing observations preserved. No new Swedish-language or generative-model quality is claimed.

## Compiled repeated-depth routes (EXP023)

`tokenizer_engine.compiled_route_depths.compile_route_depths` builds one full byte-exact `route_decision()` and publicly exposes its immutable per-depth results, original candidates and physical callback counts for repeated same-word/same-codec k=1/3/8/16 consumers. On the [synthetic-trained real SentencePiece benchmark](experiments/compiled_route_depths/RESULTS_023.md), BPE/Unigram repeated routing improved **1.167×/1.096×**, but one-shot use regressed to **0.511×/0.480×**; all compound candidates remained dominated. Original router and all frozen studies are unchanged; **use opt-in only**. See [API guide](docs/COMPILED_ROUTE_DEPTHS.md).

## Reusable contextual evidence and first real-Swedish pair predictions (WSD006)

`tokenizer_engine.context_features` exposes an immutable, inspectable `PreparedMentionContext` per source mention and `compare_prepared_contexts()` to derive a nine-element symmetric pair-feature vector **without rereading source text**; it supports exact Unicode and UTF-8 positions and does not infer a sense ID. See [public API guide](docs/CONTEXT_FEATURE_REUSE.md) and [component benchmark ledger](docs/COMPONENT_BENCHMARKS.md).

A source-pinned, two-core real SweWiC 2.0 study trained a fixed pairwise context logistic baseline on 4,486 training-only examples and selected its threshold from 500 dev examples; the primary 999-case duplicate-excluded test reached **538/999 (53.85%)** against **500/999 (50.05%)** always-same and **514/999 (51.45%)** lexical overlap. The **paired improvement is not statistically significant** (exact p=0.1146); the work does **not** solve semantic word identities, Swedish compound segmentation or generative language-model tokenization. See the [complete positive and negative evidence](experiments/swewic_context_baselines/RESULTS_WSD006.md).

## Competitive actual-codec compound routing (EXP024)

[EXP024](experiments/competitive_codec_routes/RESULTS_024.md) measures six actual SentencePiece BPE/Unigram codecs using the frozen synthetic EXP012 train/validation/test fixture. The public original-decoder-verified `route_decision` at k1 exactly matches EXP012's adaptive held-out counts; the BPE512 hybrid within-model saving is **194→191 tokens** (three accepted compounds) and k16 adds no gain. However, the **complete one-shot lexical preparation plus routing** is **~13–16× slower than ordinary codec-only** on the 93-word synthetic test. Pre-prepared four-depth compiled routing still improves **1.48–1.58×**. No API/default is changed, and there are no real Swedish or generative LM quality claims. See [consumer workflow](docs/COMPETITIVE_CODEC_ROUTING.md).

## Opt-in lexical score evidence (EXP026)

`CompoundTokenizer.lexeme_log_weights` lazily exposes a **read-only, reusable**
`lexeme → math.log1p(frequency)` mapping when a caller requests it. It incurs
no new cold-construction cost, does not alter the original lexical dynamic
program or default route results, and retains pickle compatibility.

The preregistered [EXP026 tests](experiments/lexeme_weight_reuse/RESULTS_026.md)
**rejected eager hot-path score caching**: two exact-source runs found
<1.05× component gains and an ~10% construction regression.
No performance promotion is justified; see the [public API guide](docs/LEXEME_LOG_REUSE.md).

## Explicit dense-ambiguity lexical ranking (EXP027)

`tokenizer_engine.bounded_compounds.BoundedCompoundTokenizer` is an
**opt-in** subclass that retains stable ranked DP candidate buckets without
re-sorting every new path. It shares the original lexicon and inherited
conservative `decide` behavior; the default `CompoundTokenizer` remains
source-identical. Two exact original-source synthetic benchmarks show
**6.086×/6.072×** faster dense decisions, with **2,192/2,192 complete
public-output parity checks** across both runs. But sparse, Unicode and
no-match analyses were slower, so **do not enable by default**. See the
[API guide](docs/BOUNDED_RANKING_BUCKETS.md) and
[complete benchmark evidence](experiments/bounded_ranking_buckets/RESULTS_027.md).
No real Swedish or generative-model quality gain is claimed.

## Experimental one-scan adaptive lexical ranking (EXP028)

`AdaptiveCompoundTokenizer` selects original or bounded DP ranking from the
lexical edge graph **already scanned once**, exposing frozen
`AdaptiveAnalysisEvidence` with the selected strategy, complete ranked
hypotheses and source-work counters. A separate
`prepare_adaptive_compound` API creates a conservative
`CompoundSnapshot` plus those counters **without re-reading the lexical
source**, for repeated downstream consumers.

**Do not enable by default.** Three independent exact-checkout three-arm
benchmark receipts on the same fictional fixture found **5.632–6.078× dense
component speedups**, but sparse and Unicode analyses consistently regressed
~8–9% against the original. The empty-edge fast path improved unknown
analysis **1.344×** in the amended run; the frozen mixed-workload guard
failed all three runs. All **405 original timing observations and 6,576
full-output comparisons** are retained. See [the public API guide](docs/ADAPTIVE_COMPOUND_RANKING.md),
[full EXP028 results](experiments/adaptive_compound_ranking/RESULTS_028.md)
and [component ledger](docs/COMPONENT_BENCHMARKS.md). No generative or
real Swedish quality gain is claimed.

## Existing shallow one-shot routing path (EXP025)

[EXP025](experiments/one_shot_routes/RESULTS_025.md) finds no need for a new API: when only one k=1 or k=3 lexical route is requested, existing `route_word(..., top_k=k)` avoids `prepare_compound()`'s eager top16 ranking. On the historical 93-word synthetic SentencePiece fixture, the direct route matched **744 complete public k1/k3 outputs** and improved one-shot routing latency **1.172–1.195×** at k1. **But it still cost ~14–17× ordinary encode+decode.** The direct vs prepared-depth equivalence is **not proven for all ambiguous tie cases**. Repeated consumers should retain explicit snapshot/compiled routing only after profiling; no default changes. [Usage guide](docs/ONE_SHOT_ROUTE_COST.md).

## Independent WSD006 source experiments — both historical records preserved

Two independently preregistered studies use the historical **WSD006** label, but have **distinct original source directories, protocols, features and receipts**: [nine-feature context reuse and logistic](experiments/swewic_context_baselines/RESULTS_WSD006.md), and [train-only IDF contextual cosine plus a seven-feature logistic](experiments/swewic_prediction/RESULTS_WSD006.md). The latter reports **542/999 (54.25%)** exact-pair-clean accuracy versus its own always-different baseline of **499/999**; the former reports **538/999 (53.85%)** versus its own always-same baseline of **500/999**. These numbers **do not** establish a 542-vs-538 winner without an exact same-case paired comparison. The train-IDF study's fixed 15% desired selected-error gate abstained on all cases, a negative result.

The public [research navigator](tools/research_ledger.py) lists both original directories under `inventory(Path("."))["study_id_collisions"]["WSD006"]` without rescanning the source tree. See the [complete parallel-study qualification, failures and replay results](docs/WSD006_PARALLEL_STUDIES.md). Neither result authorizes a new trained generative tokenizer, source-disjoint semantic generalization, or real Swedish compound segmentation.

## Exact same-case evaluation reuse (WSD007)

New `tokenizer_engine.paired_binary_eval` exposes a public, immutable `BinaryEvaluationSnapshot` with one-pass source input, retained original case identities/gold/decision evidence, a read-only case-ID map and stable SHA-256 fingerprints. `compare_binary_evaluations()` reuses those caller-owned snapshots to report both-correct, both-wrong and model-exclusive correctness, all original abstentions and an **exact rational two-sided paired test**, without rereading source files or introducing a hidden cache. [API guide](docs/PAIRED_BINARY_EVALUATION.md).

A source-pinned **exploratory post hoc** comparison of the two independently frozen WSD006 real-Swedish SweWiC models examined the **same 999 exact-pair-clean test cases**: 359 jointly correct, 278 jointly wrong, nine-feature logistic correct only on 179 and train-IDF cosine correct only on 183 (**p≈0.87474**, no established head-to-head winner). Its [complete original result](experiments/swewic_paired_comparison/RESULTS_WSD007.md) preserves the raw numerical receipt and both historical source audits. The oracle-only 721/999 possible if someone knew the true label is **not a deployable model**; the paired snapshot API itself has **no measured speedup**. No pretrained/generative tokenizer, Swedish compound-segmentation or approved synonym claim follows.

## Shared binary gold/source evidence (EXP029)

When **four or more model prediction streams** use the same validated original gold labels and case IDs, optional `tokenizer_engine.binary_gold_reuse` avoids repeating source-ID sorting, validation and gold hashing per model. The fully public immutable `CompiledBinaryGoldCohort` exposes original ID/gold evidence; `compile_binary_gold_cohort()` pays the initial source cost once; `prepare_predictions_for_cohort()` returns the **exact ordinary WSD007 `BinaryEvaluationSnapshot`**, including source/decision SHA-256 and exact paired results.

The original synthetic **999-case, four-model cold** comparison improved **1.111×**, eight-model **1.387×**, sixteen-model **1.550×**, but **one-model cold regressed to 0.521×**. All four complete two-core runs—including original adverse observations—are archived and independently auditable. **Retain default one-model preparation** and explicitly profile reuse rather than assuming a free cache. [API guide](docs/BINARY_GOLD_COHORT_REUSE.md), [full results](experiments/binary_gold_reuse/RESULTS_029.md) and [component benchmark ledger](docs/COMPONENT_BENCHMARKS.md). No Swedish prediction improvement, pretrained generative tokenizer or LM throughput claim follows.

## Opt-in streaming compound ranking — EXP030

The standard-library StreamingCompoundTokenizer ranks with original stable
sorting until a state bucket holds four competing paths, then promotes that
bucket alone to reusable bounded-key binary insertion. It avoids a global
word-density pass, scans lexical source exactly once and exposes inspectable
StreamingAnalysisEvidence from that scan. The **original default stays unchanged**.

The original 8-path experiment **failed** its preregistered guard despite a
5.013× dense synthetic gain: it reached only 81.4% of bounded-only dense
speed. A separately frozen 4-path follow-up **passed** its threshold:
5.612× dense, 1.059× sparse, 1.061× Unicode, 1.591× unknown, 1.166×
medium, 1.092× shallow and 1.113× independent fictional overlap
holdout, with approximately neutral constructor cost. All 405 original
raw timing samples and 7,776 complete public-output equality checks
remain independently auditable. **Use opt-in only**, not as a new default
or evidence of real Swedish/generative-model quality.
[Usage guide](docs/STREAMING_BUCKET_PROMOTION.md);
[full positive and negative evidence](experiments/streaming_bucket_promotion/RESULTS_030.md).

## Reuse full lexical decisions without scanning the source twice (EXP031)

When multiple downstream consumers require both public lexical-source work
diagnostics and a full conservative routing snapshot, call
prepare_streaming_compound(tokenizer, word). It creates the identical
original CompoundSnapshot and inherited known-word collision decision
from one complete original source scan. The shared
compile_compound_snapshot_from_analyses method builds original decisions
from trusted, pre-ranked 16-beam evidence; EXP028's adaptive prepared
adapter now reuses the same implementation.

The exact-source, two-CPU matched-work benchmark improved **1.604×
sparse, 1.977× dense, 1.621× Unicode and 1.380× unknown** over the
previous two-pass workflow, with 440 exact comparisons and 456 observed
lexical source-position callbacks avoided. The original, cheaper
prepare_compound(snapshot-only) remains preferred for one-off callers
who do not require diagnostics. All 108 original timing observations,
source pins and negative controls are preserved and audited. No
trained-language-model quality claim follows.
[Public guide](docs/PREPARED_LEXICAL_REUSE.md) and
[complete EXP031 results](experiments/prepared_lexical_reuse/RESULTS_031.md).

## Explicit batch reuse of repeated exact lexical evidence (EXP033)

When a caller supplies the same word surface many times,
`prepare_streaming_batch(tokenizer, words)` consumes the **original input
iterable once**, prepares full EXP031 lexical evidence **once per distinct
exact string**, and preserves every original occurrence via immutable
`PreparedStreamingBatch.at(position)` and `.for_word(word)` access.
No process-global cache, silent Unicode normalization, second source scan
on reads, or change to the original tokenizer and streaming ranker.

The frozen source-pinned, two-CPU repeated-word synthetic cohorts improved
**3.075× sparse, 3.944× dense, 2.980× Unicode and 2.514× unknown**,
with **408 exact public-output comparisons** and 70 original raw timing
observations. The required **all-unique control regressed to 0.953×**;
so this is an **explicit opt-in**, not a new default or real-language
accuracy claim. The first two invalid synthetic-vocabulary preflights are
retained as failures rather than performance measurements.
[API guide](docs/STREAMING_BATCH_REUSE.md),
[full EXP033 results](experiments/streaming_batch_reuse/RESULTS_033.md),
[complete raw receipt](experiments/streaming_batch_reuse/receipt_033.json)
and [component ledger](docs/COMPONENT_BENCHMARK_EXP033.md).

## When does repeated-word batch preparation pay for itself? (EXP035)

EXP035 measures **cold, equal-work** preparation over exactly the same
self-authored sparse/dense lexicons with 1, 2, 3, 4 and 8 repeats of
each input word. The first tested ratio exceeding **1.05× in both families**
was **2 occurrences per distinct word** (1.745× sparse, 2.062× dense);
8 repeats delivered 4.758×/8.210× on these isolated component workloads.
However, the sparse all-unique workload **regressed to 0.952×**, and a
weak-repeat group (16 distinct words, one extra duplicate) was just 1.029×.
This is **not** a universal two-repeat threshold.

The original GitHub-checkout 2-CPU experiment preserves **154 individual
timing observations** and **718 exact full snapshot/k3 equalities**. Six
separate cold `tracemalloc` Python allocation probes are recorded but are
**not** process RSS or a production-memory result. Keep EXP033 batch reuse
explicitly opt-in; do not install a hidden shared cache or automatic
strategy switch on these synthetic measurements alone.
[Complete EXP035 results](experiments/batch_crossover/RESULTS_035.md),
[original raw receipt](experiments/batch_crossover/receipt_035.json)
and [separate component ledger](docs/COMPONENT_BENCHMARK_EXP035.md).

## Exact compact contextual evidence without full-token copies (EXP042)

For **many annotated mentions in the same original document**, the
opt-in `tokenizer_engine.compact_context` module reuses the already
compiled EXP037 word index, a public immutable per-document vocabulary,
and read-only token-frequency evidence. Each compact mention preserves
the original codepoint/UTF-8 offsets and local context evidence **without
repeatedly materializing the full `full_tokens` tuple**. All nine WSD006
pair features remain exactly equal to the original public comparator,
including when comparing different documents. The explicit
`materialize_prepared()` adapter recreates the historical representation
only when a caller needs it; no hidden or global caching is introduced.

On the authored synthetic 2,880-word/128-mention/256-pair workload, the
two-seed exact-checkout study measured **2.820–2.945×** faster cold
source preparation and full nine-feature comparisons, including source
compilation, and **3.368–3.511×** faster warm comparisons. Both cold
one-mention controls **regressed (0.916–0.922×)**, so the existing
`prepare_mention_context()` and `compare_compiled_contexts()` defaults
remain untouched. Peak process memory, real Swedish sense quality,
compound segmentation, causal language-model loss and inference
throughput were not measured.

The frozen protocol was renumbered EXP042 to avoid concurrent unrelated
EXP039 experiments; **all 12 complete two-seed original checkout jobs**
and their 648 raw timing observations (108 official plus 540 separate
incidental pre-renumber observations) are preserved and independently
audited. [API guide](docs/COMPACT_CONTEXT_REUSE.md),
[full results](experiments/compact_context/RESULTS_042.md) and
[component benchmark entry](docs/COMPONENT_BENCHMARK_EXP042.md).

## Complete codec routing once per repeated word (EXP043)

`CompiledStreamingRouteBatch` composes the existing EXP033
`PreparedStreamingBatch` with EXP023's byte-exact `CompiledRouteDepths`
**once per distinct exact word**, retaining complete original public
candidate, ID and known-whole-word decision evidence at k=1/3/8/16.
`route_at(position, depth)` and `route_for_word(word, depth)`
expose the same immutable output for duplicates without rescanning
the lexical source or re-calling the encoder/decoder. The original APIs
and default behavior are unchanged; codec state remains caller-owned.

An exact-GitHub, two-seed, 2-core paired experiment measured a
**genuine SentencePiece BPE 0.2.1 codec** trained on authored fictional
forms: **2.643–2.721× sparse, 1.181–1.182× dense, 2.630–2.641×
Unicode and 2.795–2.802× unknown** cold repeated-word speedups.
The **all-unique BPE control regressed to 0.943×** in one seed, and
two separately trained model-file SHA hashes differed despite identical
training input/route outputs; neither limitation is suppressed.
The **280 original timing samples and 3,264 exact public route
comparisons** are preserved with source/model fingerprints and an
independent auditor. This is **opt-in codec component** reuse, not
learned Swedish morphology, new model quality or vLLM throughput.
[API guide](docs/BATCH_CODEC_ROUTE_REUSE.md),
[full EXP043 results](experiments/batch_codec_routes/RESULTS_043.md) and
[component benchmark ledger](docs/COMPONENT_BENCHMARK_EXP043.md).

## Explicit cross-document vocabulary reuse for repeated context pairs (EXP045)

For **many pair comparisons involving the same two immutable EXP042
document sources**, the new opt-in `tokenizer_engine.compact_source_pair`
module compiles their common vocabulary once and exposes it publicly
through `CompiledCompactSourcePair.common_vocabulary`. Its
`.compare(left, right)` reuses that source-level evidence alongside
the exact per-mention missing-type sets to produce **all nine original
WSD006 features**, matching the unchanged public EXP042 comparator.
The two original source **object identities** are checked; a matching
SHA fingerprint alone is not used to authorize reuse.

The frozen original two-core Python 3.11 experiment (two independent
hash seeds, nine paired rounds each) demonstrated **5.10–5.42×**
improvement on a synthetic 256-cross-document-pair × four-consumer
workload, including pair compilation in the cold arms. Both required
cold-batch acceptance gates passed and **512/512** exact full feature
vectors matched per seed. **One-off comparisons regressed to
0.959–0.964×** and therefore retain the direct default. All **108
original raw timing observations**, source hashes, negative controls
and independent mutation-audited receipts remain preserved.

This is source-specific feature-component performance only. No
trained tokenizer, real Swedish sense accuracy, language-model loss,
peak-memory or production inference claim follows.
[Public API guide](docs/COMPACT_SOURCE_PAIR_REUSE.md),
[full EXP045 results](experiments/compact_source_pair/RESULTS_045.md),
[component ledger](docs/COMPONENT_BENCHMARK_EXP045.md).

## Accuracy-first reviewed context frames (WSD008)

The opt-in, standard-library-only `tokenizer_engine.contextual_frames` module
provides caller-reviewed, source-auditable evidence for **ambiguous words,
gapped idioms/metaphors, and optionally constrained compound interpretations**.
It matches exact original mention spans with bounded before/after anchors,
positive/negative nearby cues and safe reversible compound lexemes. Contradictory
sense frames abstain; repeated frames from one source family count as one vote.

This is **not** a pretrained semantic predictor, automatic synonym generator or
reported improvement on real Swedish test accuracy. WSD001's conservative
evidence-fusion defaults and WSD003's direct-only reviewed synonym forms remain
unchanged. See [WSD008 usage and limitations](docs/CONTEXTUAL_FRAMES.md),
[frozen protocol](experiments/contextual_frames/PROTOCOL_WSD008.md), and
[authored regression tests](tests/test_contextual_frames.py).

## SEM001 — Accuracy-first compound, metaphor and synonym scorecard

The independently scored, first-party authored [SEM001 Swedish meaning-choice
benchmark](docs/SEMANTIC_ACCURACY_BENCHMARK.md) fixes 36 public examples:
12 compound interpretations, 12 literal/figurative contrasts, and
12 context-sensitive word-sense/paraphrase choices. Each category contains
five A, five B and two required abstentions. The CLI reports per-phenomenon
and macro exact accuracy, clear-case coverage, selective precision, unsafe
confident errors, abstention-control accuracy and contrast-group consistency.

Static label-free references score **15/36 (41.67%)** for always A and
always B, or **6/36 (16.67%)** for abstain-all. These are authored diagnostic
baselines, *not* Swedish heldout model measurements. No trained predictor
is bundled. See the [frozen protocol](benchmarks/semantic_choices/PROTOCOL_SEM001.md)
and [original results](benchmarks/semantic_choices/RESULTS_SEM001.md).

## WSD011 — Audited contextual sense alignment

The optional `tokenizer_engine.semantic_alignment.compare_selected_senses()`
combines already selected, exact-original source-bound senses with the
reviewed WSD003 `SenseLexicon` to distinguish **identical/direct synonyms**,
**different senses of the same lemma**, **related but non-interchangeable**
words, and **abstention** when independent evidence is missing. It never
infers synonym transitive closure or rewrites original text.

All **50 focused regression tests passed** in the
[original verification](https://github.com/Hugloss/tokenizer-engine/actions/runs/49400236059).
These test first-party authored lexicon safety—not real Swedish semantic
prediction accuracy. See [API documentation](docs/SEMANTIC_ALIGNMENT.md),
[protocol](experiments/semantic_alignment/PROTOCOL_WSD011.md) and
[results](experiments/semantic_alignment/RESULTS_WSD011.md).

## WSD010 — Per-occurrence reviewed cue evidence

The opt-in `tokenizer_engine.contextual_cues` module turns explicitly
reviewed, caller-supplied phrase, directional and compound-suffix clues
into **source-anchored evidence for each individual occurrence** of an
ambiguous word. It preserves exact original Unicode/UTF-8 cue spans,
stops on punctuation and another same-form focus, then passes its
separately declared evidence families to the **unchanged WSD001**
conservative score/margin/abstention router. WSD008 structured context
frames can supply additional evidence explicitly; WSD009-reviewed
phrase rendering and WSD003 direct-only synonyms remain **separate
approval-gated tasks**, never automatic substitutions.

The original 29-rule, 44-case **first-party authored, rule-co-designed**
controlled fixture measured **42/44** correct complete meaning/abstention
outcomes and **15/16** repeated-occurrence cases with anchored evidence,
versus **28/44** and **1/16** for intentionally weak whole-document cue
matching. The new provider abstained on all **8/8** authored ambiguity
controls but also missed **two** clear digital-file examples with
discontinuous phrases; both remain in complete archived receipts.
These are **not independently blinded natural Swedish accuracy
estimates** or evidence that synonyms, metaphors or compounds are
generally understood. No default predictor or decoder is changed.

The study was originally frozen as EXP050 before a concurrent
root-split EXP050 was discovered, then administratively named **WSD010**
without changing the original preregistration, raw predictions or
code hash. [Public API guide](docs/ANCHORED_CONTEXT_CUES.md),
[study protocol](experiments/anchored_cue_evidence/PROTOCOL_WSD010.md),
[original empirical results](experiments/anchored_cue_evidence/RESULTS_WSD010.md),
[immutable-history amendment](experiments/anchored_cue_evidence/AMENDMENT_WSD010_01.md)
and [independent source/score auditor](experiments/anchored_cue_evidence/audit.py).

## WSD012 — Prior-public stress test: WSD010 has narrow cue coverage

The independently frozen **WSD012** read-only study reused the **exact
original WSD010 reviewed cue inventory without learning, changing the
WSD001 thresholds, or seeing BENCH046 gold inside the predictor**.
It evaluated all 56 earlier-published, first-party-authored BENCH046
cases: only **14/56** focus words have a reviewed WSD010 rule, while
the remaining **42/56** are explicitly unsupported and abstain.
WSD010 scored **19/56** including abstentions versus **10/56** for an
always-abstain baseline; supported cases were **12/14** correct, but
answerable coverage overall was only **9/46**. All **10/10**
underdetermined prompts abstained; two supported digital-file/idiom
cases were missed by low support. No confidently wrong selection
was observed in this small selected subset.

The public challenge was **already visible during WSD010
development**, so this is not blinded independent held-out accuracy.
The finding is limited source vocabulary and low broad coverage,
not a new Swedish comprehension model. The two successful
hash-seed runs preserve all 56 original predictions and failures
with a source-pinned independent auditor; no default behavioral
change or private question-bank material was introduced.
[Original protocol](experiments/wsd010_public_transfer/PROTOCOL_WSD012.md),
[full negative and positive results](experiments/wsd010_public_transfer/RESULTS_WSD012.md),
[seed-0 raw outcome](experiments/wsd010_public_transfer/receipt_WSD012_seed0.json),
[seed-123 raw outcome](experiments/wsd010_public_transfer/receipt_WSD012_seed123.json).


## Spelling-variant candidate evidence (EXP051)

The opt-in `tokenizer_engine.spelling_variants.SpellingVariantIndex` compiles a caller-owned vocabulary and reviewed aliases into reusable lookup buckets. The optional `swedish_variant_keys` profile proposes Swedish-style alternative spellings (Öhrnar → Örnar, Vexthuset/W3xthuset → Växthuset); exact original and unique normalized forms retain precedence. Unreviewed suggestions are never auto-accepted, even when unique. Distinct names and homophones remain distinct, and original UTF-8 bytes are untouched. See the [API guide](docs/SPELLING_VARIANT_EVIDENCE.md) and [69-case authored diagnostic](experiments/spelling_variant_evidence/RESULTS_051.md); no real Swedish classification or pronunciation quality is established.


### Swedish initial-sound evidence (EXP052)

For wider sound-inspired candidate retrieval, supply `tokenizer_engine.swedish_initial_sound.swedish_initial_sound_keys` as the `SpellingVariantIndex` key builder. It composes all EXP051 spelling keys unchanged with a separate lower-priority initial j/sj/tj hypothesis. [EXP052](experiments/swedish_initial_sound/RESULTS_052.md) retrieved 21/24 fresh authored variant probes, versus 0/24 for EXP051 on that same diagnostic, while retaining 23/23 literal word/identifier controls. More ambiguous candidates were observed; fuzzy suggestions still never authorize a trusted form. This is not a full pronunciation model or production quality claim.


### Swedish ASCII spelling evidence (EXP053)

Use `tokenizer_engine.swedish_ascii_variants.swedish_ascii_variant_keys` as the `SpellingVariantIndex` key builder to compose unchanged EXP052 hypotheses with weak ASCII digraph and missing-mark candidates. Example traedgaard → Trädgård, rormokare → rörmokare, waermevaexlare → värmeväxlare. [EXP053](experiments/swedish_ascii_variants/RESULTS_053.md) retrieved 26/31 fresh authored variant probes; prior 0/31, exact controls 20/20. Extra collisions are suggestions only. This is not a transliteration standard, segmentation or real classification evaluation.


### Contextual variant lexical retrieval (EXP054)

`tokenizer_engine.variant_retrieval.VariantRetrievalIndex` fits an immutable-in-practice, task-neutral typed vocabulary/DF on caller tokenized TRAIN documents. `LexicalToken(surface, "word")` permits opt-in OOV spelling hypotheses; `LexicalToken(surface, "literal")` preserves exact case, including protected technical IDs. Prepare each query once, then score many training documents with exact, ungated or contextual weak-evidence modes and inspect contributions. Labels and token typing remain caller-owned; there is no classifier or entity resolver in the API. [EXP054](experiments/contextual_variant_retrieval/RESULTS_054.md) found authored activity 14/24 → 22/24 ungated, 21/24 contextual; parts 14/22 → 19/22 ungated, 18/22 contextual, with unchanged negative abstention. Ungated was better on this fixture and all modes missed contradictory context/identifier controls. No model promotion or real classification evidence.


### Typed source-support evidence (EXP055)

`tokenizer_engine.variant_source_support.VariantSourceSupportIndex` compiles immutable typed document postings from a fitted `VariantRetrievalIndex`. Prepare each query once; inspect one support group per distinct exact or OOV spelling source, with alternative target postings unioned, not counted as independent sources. Literal identifiers remain exact; truncated and zero-IDF contributions are excluded. [EXP055](experiments/variant_source_agreement/RESULTS_055.md) tested experiment-only exact/all-source agreement guards on separate 20-case activity/parts cohorts. All-source abstention rose to 7/7 and 9/9 but lost two answerable noisy cases in each domain. No default classifier, statistical independence, calibrated confidence, or real-world accuracy claim.

## WSD013 — Source-bounded meaning evidence and overlap safety

WSD013 corrected a concrete WSD010 source-evidence error: its
original review-cue matcher could cross newlines, Unicode line/paragraph
separators, slashes, dashes and quotes to assemble two apparently
independent supports for a sense. The **default WSD010 matcher now
requires same-line horizontal whitespace between source words**,
retaining tabs, NBSP and all original word/byte coordinates.
A **separate opt-in** `audit_cue_span_overlap`/
`route_nonoverlapping_cue_evidence` API also exposes and suppresses
duplicate or competing cues matched to overlapping exact source
characters—even if callers give the overlapping cues different
source-family names. Raw observations, accepted, suppressed and
conflicting evidence remain publicly inspectable. Disjoint source
spans do **not** prove independent linguistic evidence.

The source-frozen first-party authored **38-case** comparison preserved
**12/12** same-line positives, reduced **17/17** false vertical/
punctuation selections to abstentions in the corrected default,
and removed **4/4** additional overlapping-alias/phrase/conflict
selections through the opt-in strict adapter. Old original safety
specification: **17/38** correct; new strict: **38/38**.
Both independently measured hash seeds passed **190/190 focused
test executions**, and the historical WSD010 44-case and WSD012
56-case public transfer prediction SHA256s stayed **identical**.
These are constructed counterfactual **source-integrity controls**,
not unbiased real Swedish semantic accuracy, compound meaning,
synonym correctness, model compression or vLLM throughput.

[API guide](docs/SOURCE_CUE_SAFETY.md),
[frozen protocol](experiments/source_disjoint_cues/PROTOCOL_WSD013.md),
[full results and negative receipts](experiments/source_disjoint_cues/RESULTS_WSD013.md),
[original baseline seed-0](experiments/source_disjoint_cues/legacy_013_seed0.json),
[complete candidate seed-0](experiments/source_disjoint_cues/receipt_WSD013_seed0.json),
[independent Git-source auditor](experiments/source_disjoint_cues/audit.py)
and [explicit source-overlap tests](tests/test_source_disjoint_cues.py).

## WSD014 — Measured real Swedish contextual meaning, still exploratory

[WSD014](experiments/swewic_char_context/RESULTS_WSD014.md) reports a
preregistered train-only **character 3–5-gram contextual-similarity**
experiment on the original verified SweWiC 2.0 data. On the fixed 999
exact-pair-clean real-Swedish binary same/different test, frozen WSD006
word-IDF scored **542/999 (54.25%)**, whereas character-IDF scored
**569/999 (56.96%)**, correcting 60 baseline errors and introducing 33
(net +27, exploratory two-sided exact paired p≈0.006695). Development-only
results were 273/500 versus 285/500. The 50/50 hybrid scored 555/999.

**Scientific limit:** prior WSD006/WSD007 work already viewed this test,
so WSD014 is *not* a fresh independent superiority test. More importantly,
character-IDF still misses **391/500 same-sense pairs**; this is not
production-grade meaning understanding, metaphor/idiom interpretation,
compound semantic accuracy or safe synonym replacement. No default
model changed. [Original numeric receipt](experiments/swewic_char_context/receipt_WSD014.json),
[complete 1,500 case decisions](experiments/swewic_char_context/receipt_WSD014_cases.json),
[independent audit](experiments/swewic_char_context/audit.py) and
[verification record](experiments/swewic_char_context/VERIFICATION_WSD014.json)
preserve both improvements and failures without publishing original sentences.


### Six-view trainable neural fusion (EXP056)

[EXP056](experiments/six_view_neural_fusion/RESULTS_056.md) implements an experiment-local NumPy supervised neural model with parallel BPE, compound, spelling, sound-inspired, semantic and contextual feature branches feeding a trainable fusion layer. On 600 authored probes across nine configurations and three seeds, the full model improved mean test accuracy over BPE-only (activity 58.73% → 88.89%, parts 29.37% → 71.43%, sense 85.42% → 100%). Linear six-view slightly outperformed full on parts and dropping BPE helped both classification tasks. Not independent Swedish gold or actual taxonomy evaluation; full row receipts and ablations retained. No package dependency, default or byte codec changes.

## WSD015 — Quality tradeoff: same-sense recall versus false matches

An opt-in, standard-library `tokenizer_engine.recall_guard` API exposes
an immutable **DEV-only confusion/threshold sweep** for bounded
true-positive-recall improvements subject to minimum negative-class
support, aggregate-accuracy and positive-recall constraints. It never
fits to test labels or assumes caller-declared source families are
genuinely independent.

Original SweWiC WSD015 kept the WSD014 model unchanged and chose a
DEV-only cutoff 0.03 versus previous 0.05. On the *same* 999 exact-pair-clean
Swedish test, same-sense recall improved **21.8% → 33.4%**, but
negative specificity declined **92.18% → 79.76%** and overall
correctness **569 → 565**. The intended 80% DEV specificity guard
therefore *failed to transport to test*. The paired exact p=0.784
does not establish an overall accuracy gain. **Do not promote this
candidate to the production default** or use it to automatically
expand synonyms/idioms.

[DEV-only policy and adverse-result guide](docs/RECALL_GUARD.md),
[frozen protocol](experiments/swewic_recall_guard/PROTOCOL_WSD015.md),
[complete negative outcome](experiments/swewic_recall_guard/RESULTS_WSD015.md),
[original source-redacted receipt](experiments/swewic_recall_guard/receipt_WSD015.json)
and [independent no-network auditor](experiments/swewic_recall_guard/audit.py).

## WSD017 — Positive-only synonym-equivalence abstention (negative audit)

An optional standard-library `tokenizer_engine.positive_only_gate`
provides immutable calibration-derived positive-candidate or
**abstain** evidence; it never infers negative/different meaning,
automatically rewrites source text or asserts that a similarity
threshold proves a reviewed synonym.

The original WSD017 source-free experiment used only original audited
WSD015 **DEV numeric** evidence, partitioned by a fixed case-ID hash
into 300 calibration and 200 separate DEV audit cases. A stricter
positive cutoff 0.15 improved calibration selected precision to
**87.5%**, but DEV audit precision remained **76.92%** under both
cutoffs while positive predictions fell 26→13 and same-sense recall
19.8%→9.9%. **The prespecified audit improvement failed.**
No production model/default or approved paraphrase changed.

[Policy and limitations](docs/POSITIVE_EQUIVALENCE_GATE.md),
[protocol](experiments/positive_equivalence_gate/PROTOCOL_WSD017.md),
[negative results](experiments/positive_equivalence_gate/RESULTS_WSD017.md)
and [source-free evidence audit](experiments/positive_equivalence_gate/audit.py).

## WSD018 — Real Swedish WiC ensemble reliability: negative admission

WSD018 adds an **opt-in, source-neutral and label-blind** reusable
`binary_vote_portfolio` API to compare fixed Boolean vote
combinations without retraining a model, seeing gold labels in
inference, changing existing WSD014/WSD001 defaults, or copying
publisher sentences. The public prepared snapshot retains all three
original named votes and a source fingerprint; unanimous or pairwise
disagreement can produce an explicit abstention rather than a false
confidence. Three correlated model votes are **not** independent
semantic sources.

The preregistered WSD018 DEV-only admission gate **rejected all three**
full-coverage committee alternatives. On original source-pinned
SweWiC clean 999, the WSD014 char-context reference stays **569/999**.
Positive union increases same-sense detections from **109/500** to
**130/500**, but false positives increase from **39** to **62** and
total correct regresses to **567/999**. Unanimity selects only
**906/999**, with **509/906 = 56.18% selected accuracy**,
below the original **56.96%** full-coverage reference. A fixed
50/50 score blend at the same threshold is algebraically identical
to the majority vote, and a unanimity vote adds no confidence
independent of word/character agreement. No ensemble is promoted.

Both original 1,500-case DEV/TEST prediction portfolios are archived
losslessly under independent hash seeds, with failures, abstentions,
real publisher original trace digests and an independent auditor.
This is a **post-existing-test exploratory replication** on already
observed real Swedish WiC labels, not a fresh blind evaluation or a
verified new compound, metaphor, idiom or synonym interpreter.
[Public API](docs/BINARY_VOTE_PORTFOLIO.md),
[frozen protocol](experiments/swewic_binary_portfolio/PROTOCOL_WSD018.md),
[complete results](experiments/swewic_binary_portfolio/RESULTS_WSD018.md),
[original seed-0 data](experiments/swewic_binary_portfolio/original_WSD015_seed0.json.xz.b64)
and [source-independent auditor](experiments/swewic_binary_portfolio/audit.py).


**Naming provenance:** this separately measured portfolio was
originally preregistered as WSD015 before independent WSD015
recall-guard PR #97 merged. The original source/git and
WSD015-labeled redacted seed receipts are unmodified and pinned;
see [WSD018 amendment](experiments/swewic_binary_portfolio/AMENDMENT_WSD018_01.md).


### Adaptive pair fusion on unseen lexical families (EXP057)

[EXP057](experiments/adaptive_pair_fusion/RESULTS_057.md) extends the experiment-local six-view architecture with input-conditioned softmax branch weights and an exactly parameter-matched additive residual control. On 96 held-out synthetic pairs, BPE 70.83%, fixed 77.08%, gated 76.04%, residual 77.43% over three seeds. More neural capacity alone does not resolve identical feature-vector collisions: five unavoidable errors on the archived representations. Explicit Örnar/Öhrnar, Växthuset/Vexthuset/W3xthuset, homophones, ambiguous context and literal controls retained, including negative results. No confirmed entity matching, real Swedish/classification accuracy or default promotion.


### Shared trainable character, sound-inspired and context embeddings (EXP058)

[EXP058](experiments/siamese_lexical_embeddings/RESULTS_058.md) adds weight-shared trainable 8-unit lexical projections to the existing scalar evidence, with symmetric pair interactions and a supervised fusion head. Fresh 120-pair accuracy: scalar/fixed 83.33%, all embeddings 81.67%, context extension 84.17%, character+context extension 84.72%. Exact observable input collision bound improves from 115/120 to 120/120, but the model still fails ambiguous context hard negatives. Historical spelling examples reproduced separately; no independent Swedish gold, real taxonomy or pronunciation claim. All 33 fits and negative findings preserved, no default change.

### Reusable prepared character evidence (CHAREVID001)

The standard-library-only `tokenizer_engine.char_evidence` module
exposes TRAIN-only, source-owned within-word character 3/4/5-gram
TF-IDF cosine **evidence** without taxonomy/class labels or learned
weights shipped by the package. This is a general reusable method,
separate from the classifier-specific `CHARREF002` abstention gate.

```python
from tokenizer_engine.char_evidence import compile_char_evidence
profile = compile_char_evidence(approved_train_descriptions, fold_case=False)
prepared = profile.prepare("axialkullager")
scores = profile.cosines(prepared)  # score per TRAIN document, no class labels
```

A prepared query is bound to the exact fitted profile; identical original
word spans/UTF-8 are never rewritten. Feature sets and exact shared grams
are accessible on explicit request and may contain private supplier or
company terminology, so callers must not log or publish them. Fitted
objects and prepared queries reject pickle export and hide private terms
from ordinary repr. No source authorization, SNI feature scrubbing,
supplier identity verification, class ranking or calibrated confidence
is performed by this module.

[Predeclared contract](docs/CHAREVID001_PREPARED_CHARACTER_EVIDENCE.md) and
[verification/negative controls](docs/CHAREVID001_VERIFICATION.md) report
**192/192 exact cosine matches** with frozen CHARREF001 and **34/34 local
focused tests per hash seed** across CHAREVID001, CHARREF001 and
CHARREF002. The original source benchmarks, full native checkout suites
and real source-backed SNI/parts accuracy qualification remain separate.


### Role-conditioned contextual metric (EXP059)

[EXP059](experiments/role_context_metric/RESULTS_059.md) tests a specialized context-only objective using caller-provided support/exclusion cue roles. Matched 513-parameter learned bag 50%, order 58.10%, role 90.05%, signed role 91.67% on 144 held-out synthetic pairs; fixed exact signed overlap 75%. Signed role gets all 120 known-cue pairs correct per seed, but OOV cases cannot be distinguished and false accepts persist. These are controlled annotations, not a natural-language parser, independent Swedish sense gold or production classifier. All 12 fits and exact input bounds preserved.

## WSD021 — Repeated focus words cannot borrow another occurrence's sense cues

WSD008's reviewed contextual frames previously bounded source matching
by punctuation, line breaks and declared cue distance, **but not by a
second occurrence of the very same focus word** in one clause. A
`max_gap` ordered frame could skip the second `bilade`;
cue windows could borrow `ner` or `upp` from its context; and
a later `handduken inte` could block an earlier valid idiom frame.

[**PR #109: WSD021**](https://github.com/Hugloss/tokenizer-engine/pull/109)
corrects both after/before ordered anchors and source-local cue/block
windows. A second **casefold-identical original focus** is now a
hard evidence barrier, while normal exact-case frame lookup, real
source Unicode/UTF-8 offsets, different intervening words,
original horizontal punctuation/line gap semantics and
WSD001 evidence thresholds remain unchanged.

On 36 **predeclared first-party reviewed source-integrity probes**,
unchanged WSD008 gave **22/36** correct source-local frame matches,
including 9 incorrect borrowed matches, 4 spurious meaning conflicts
and 1 wrongly blocked frame. The revised matcher scored **36/36**
with **22/22 original correct** retained and no incorrect
borrowed evidence in the authored cohort. The exact original
two-hash-seed 36-case receipts and all negative original cases are
preserved. This is not an independently reviewed natural Swedish
sense/compound/idiom/synonym test, nor an additional learned
semantic model or a model-default promotion.

[Reviewed frame consumer guide](docs/CONTEXTUAL_FRAMES.md),
[predeclared protocol](experiments/mention_local_frames/PROTOCOL_WSD021.md),
[source-pinned results](experiments/mention_local_frames/RESULTS_WSD021.md),
[old original 36-case seed0 receipt](experiments/mention_local_frames/legacy_WSD021_seed0.json),
[complete corrected seed0 comparison](experiments/mention_local_frames/receipt_WSD021_seed0.json),
[independent source auditor](experiments/mention_local_frames/audit.py)
and [negative mutation tests](experiments/mention_local_frames/test_audit.py).


### Automatic contextual role extraction (EXP060)

[EXP060](experiments/automatic_context_roles/RESULTS_060.md) learns ordered
support/exclusion source spans or null directly from a raw sentence and exact
focus span. On 156 held-out authored mentions and 144 pair decisions (three
seeds), role accuracy incl. null rises from raw ranker 50.64% to structured
88.46%; safe pair accuracy rises from 63.19% to 88.19%. Unbounded structured
argmax reaches 89.96%/89.12%, so explicit boundary benefit is not demonstrated;
the DEV-selected thresholds also fail to improve TEST. Repeated mentions,
conflicting roles and OOV limits remain. All model/receipt replays exact,
no default promotion or independent real-language accuracy claim.


### Factorized contextual polarity (EXP061)

[EXP061](experiments/factorized_context_roles/RESULTS_061.md) independently
crosses wording, roles and mention layouts. On 396 held-out authored
mentions and 384 pair decisions (three seeds), bounded structured argmax
gets 81.82% role/null and 85.42% safe decisions, while category-factorized
argmax gets 100% and 98.96% (matches supplied-role oracle). OOV binary
meanings remain unrecognized; the DEV-selected factorized cutoff causes
large test coverage loss, all 12 oracle failures are from the unchanged
semantic metric in seed 17, and hand-authored operator categories plus
identical scoped layout tokens limit interpretation. Full replay/evidence
retained; no default promotion or independent natural-language claim.
