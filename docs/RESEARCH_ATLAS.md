# Tokenizer-engine research atlas — evidence and reusable methods

**Scope:** Index independently reviewed research *by directory*, not by EXP number. This atlas is a navigational summary for a growing experimental public library, **not an authoritative dataset catalog, source-rights attestation, publication archive, or model leaderboard**. Canonical data source metadata belongs in `Hugloss/data-index`; original source acquisition belongs in `Hugloss/data-acquisition`.

The authoritative machine-readable interpretation is [RESEARCH_REVIEW.json](RESEARCH_REVIEW.json); its keys are experiment paths. The current source tree is scanned afresh by [research_ledger.py](../tools/research_ledger.py) whenever this inventory is requested. **Do not copy the numeric table below into an editable duplicate registry or silently renumber previous protocols.**

## Identity collisions in the immutable research history

The following unrelated studies intentionally retain their already committed numbers:

| Historical ID | Distinct directories | Why it matters |
| --- | --- | --- |
| EXP008 | [`real_swedish`](../experiments/real_swedish/) and [`compound_lattice`](../experiments/compound_lattice/) | The former ran non-teacher baselines, supervised and neural arms on admitted CoDeRooMor gold (teacher comparison still blocked); the latter is a **completed synthetic lexical analyzer experiment**. |
| EXP010 | [`root_connectivity`](../experiments/root_connectivity/) and [`sentencepiece_compounds`](../experiments/sentencepiece_compounds/) | Mathematical root-partition feasibility is not a SentencePiece training result. |
| EXP011 | [`causal_byte_accounting`](../experiments/causal_byte_accounting/) and [`marker_free_compounds`](../experiments/marker_free_compounds/) | Exact probability accounting is not the same question as tokenizer fertility. |
| EXP012 | [`contextual_senses`](../experiments/contextual_senses/) and [`hybrid_compounds`](../experiments/hybrid_compounds/) | Word-sense selection and subword token-count efficiency are distinct goals. |
| WSD006 | [`swewic_context_baselines`](../experiments/swewic_context_baselines/) and [`swewic_prediction`](../experiments/swewic_prediction/) | Independently frozen nine-feature source-reuse and seven-feature train-IDF comparison studies share a historical ID but use different source-bound protocols, models and receipts. Do not rank their headline 538/999 and 542/999 without same-case paired predictions. |

The full stable referent is `<repository>@<commit>:experiments/<directory>/<file>`, not just the EXP ID. Some newer experiments use a separate `WSD###` namespace; the navigator parses both `PROTOCOL_012.md` / `PROTOCOL_WSD002.md` and the frozen `WSD003_PROTOCOL.md` naming convention without renaming evidence. `LOOKUP_PROTOCOL_WSD003.md` is a *separate component benchmark*, not a second primary protocol. `contextual_senses` also contains separately frozen `WSD001_PROTOCOL.md` / `WSD001_RESULTS.md` alongside its earlier EXP012; the scanner retains EXP012 as that directory's primary identity and does not misclassify WSD001 as a duplicate primary. The canonical identity remains the directory.

## Derived evidence families within a study directory

A directory is still the canonical, unrenumbered study identity; **not every frozen result or receipt in that directory belongs to its primary study**. The public `tools.research_ledger.EvidenceFamily` record exposes `identity`, `role`, `protocol`, `result`, `receipts`, `verification`, `auditors` and qualified `evidence_gaps`, computed **from the same single file walk** as the original inventory. The caller can reuse `StudyRecord.evidence_families` rather than reading or scanning source files again.

After the post-merge EXP022/context review repair, the synchronized source snapshot contains **39 study directories and 41 individually identified evidence families**: 39 primary studies (including EXP018–EXP031, the separately frozen unnumbered `context_reuse` study, WSD004's synthetic reliability guard, and WSD005's real Swedish **source-readiness** study), a later **WSD001 secondary study** within `contextual_senses`, and the separately preregistered **WSD003:LOOKUP component benchmark** within `sense_lexicon`. The original `context_reuse` source owns `PROTOCOL.md`, `RESULTS.md`, and `receipt.json`; the navigator recognizes this **one exact directory-scoped historical exception** without renaming evidence, fabricating an EXP number or accepting generic unnumbered protocols elsewhere. Its absent standalone verification file remains a reported evidence gap. The latter's `receipt_lookup_WSD003.json` belongs to **WSD003:LOOKUP only**; it does not prove a primary WSD003 study-level original receipt exists. The scanner preserves existing directory-wide `StudyRecord.receipts` for consumers that need a full file list, while the parent `evidence_gaps` now considers **only its own primary family**. Unknown receipt/verification names remain visible in `unassigned_receipts` and `unassigned_verification` rather than silently attributed.

```python
from pathlib import Path
from tools.research_ledger import scan_experiments

studies = scan_experiments(Path("."))
for study in studies:
    for family in study.evidence_families:  # no second source-file walk
        print(study.key, family.identity, family.role,
              family.protocol, family.receipts, family.evidence_gaps)
```

These are source-path claims, not validated receipt contents, independent publication rights, model quality, or a new benchmark result. Named component reports and their existing source auditors remain the authoritative measurement evidence. Preflight-only families are not promoted simply because they have a protocol.

## Reviewed evidence and limitations

Each row links the **original experiment-owned evidence**. The classification is an editorial interpretation; actual numbers, SHA-256s, failures, negative controls and frozen sources remain with that experiment.

| Study directory | Evidence category | Durable finding and important limitation |
| --- | --- | --- |
| [component_semantics](../experiments/component_semantics/RESULTS_005.md) | Negative synthetic | Component pooling/pairs do not recover unseen arbitrary opaque constituent meanings; oracle boundaries; raw receipts **not** committed. |
| [interior_identifiability](../experiments/interior_identifiability/RESULTS_006.md) | Mixed synthetic | Interior slots help a deliberately interior-dependent construction, but strong char TF-IDF still wins. |
| [learned_boundaries](../experiments/learned_boundaries/RESULTS_007.md) | Mixed synthetic | Test-time oracle boundaries can be replaced by a synthetic learned gap predictor; not real Swedish generalization. |
| [real_swedish](../experiments/real_swedish/RESULTS_008_SUPERVISED.md) | Non-teacher gold arms, teacher blocked | Admitted CoDeRooMor gold: supervised logistic F1 0.8321 recombination / 0.5936 root-disjoint, neural 0.74 / 0.47, baselines frozen. Teacher comparison (H1) and fresh held-out confirmation remain gated; no promoted model. |
| [root_component_split](../experiments/root_component_split/RESULTS_050.md) | **Positive toy structural EXP050; giant failure** | Deterministic root-connected component assignment retains **360/360** coherent authored surfaces versus EXP008's **244/360**, with **42** held-out test toy compounds versus 7 and zero root overlap. A 240/360 giant component retains rows but yields **0 test compounds and fails qualification**. No real CoDeRooMor data, morphology accuracy or tokenizer/model benefit established. |
| [compound_lattice](../experiments/compound_lattice/RESULTS_008.md) | Positive synthetic component | Reversible lexical lattice and linking-morpheme rules help authored compound forms; very few negative controls. |
| [compound_ambiguity](../experiments/compound_ambiguity/RESULTS_009.md) | Synthetic risk/coverage tradeoff | Safe abstention prevents false forced splits but also loses real compound-looking positives on a constructed collision task. |
| [root_connectivity](../experiments/root_connectivity/RESULTS_010.md) | Mathematical control | Root sharing can make fully disjoint multiway holdouts infeasible; word-level independent bootstrap may be invalid. |
| [sentencepiece_compounds](../experiments/sentencepiece_compounds/RESULTS_010.md) | Negative synthetic | Explicit separator markers increase held-out token count; actual Unigram vocabulary sizes differ. |
| [marker_free_compounds](../experiments/marker_free_compounds/RESULTS_011.md) | Negative synthetic | Component-only training often loses whole-word merges despite reversible marker-free decoding. |
| [hybrid_compounds](../experiments/hybrid_compounds/RESULTS_012.md) | Mixed synthetic | BPE512 has a small 198→191 token-count gain with hybrid training and adaptive routing; BPE384 regresses and Unigram capacities differ. |
| [causal_byte_accounting](../experiments/causal_byte_accounting/RESULTS_011.md) | Mathematical control | A selected token path's likelihood differs from the marginal probability of the decoded byte string. |
| [contextual_senses](../experiments/contextual_senses/RESULTS_012.md) | Mixed synthetic | Per-occurrence contextual evidence routes and abstains on hand-authored ambiguities; out-of-pattern uses remain missed. |
| [contextual_frames](../experiments/contextual_frames/RESULTS_WSD008.md) | **Authored WSD008 conditional frame evidence** | Frozen reviewed local context frames distinguish constructed `bilade` driving/demolition and literal/figurative idioms with exact mention/UTF-8 offsets and abstention on unknown or conflicting cases; **48/48 focused tests** passed. Not an independently learned sense model or external held-out Swedish accuracy. |
| [phrase_expansion](../experiments/phrase_expansion/RESULTS_WSD009.md) | **Authored opt-in WSD009 phrase safety** | Whole reviewed phrases avoid ungrammatical one-word idiom rewrites, enforce Unicode/UTF-8 offsets and stale/conflict guards, and preserve literal/ambiguous negative cases. **326/326 integrated two-seed tests** passed after an explicitly retained failed preflight. Sense evidence was author-supplied; no general Swedish/WSD or LM-quality claim. |
| [semantic_alignment](../experiments/semantic_alignment/RESULTS_WSD011.md) | **Opt-in authored WSD011 sense-alignment guards** | Direct reviewed sense identities/synonym edges can yield equivalent, distinct same-lemma senses can yield different, broader/derived connections stay related-not-equivalent and unknown/conflicting relations abstain. Original source and UTF-8 identity guarded; **50/50 authored tests** passed. No learned real Swedish synonym accuracy or model-quality claim. |
| [learned_sense_gate](../experiments/learned_sense_gate/RESULTS_WSD002.md) | Mixed fictional-numerical **WSD002** | Learned evidence-family weights raise acceptance but fail the observed-error target on IID test and distribution shift; no real sense-model promotion. |
| [sense_lexicon](../experiments/sense_lexicon/WSD003_RESULTS.md) | Positive synthetic engineering **WSD003** | Immutable sense/form/relation indices and reviewed templates preserve authored ambiguity; the [lookup benchmark](COMPONENT_BENCHMARKS.md) records 23.6598× warm synthetic lookup speed on 10k queries but a nontrivial cold-build cost. **No verified Swedish synonyms**; WSD002 shift failures remain. |
| [finite_state_byte_dp](../experiments/finite_state_byte_dp/RESULTS_013.md) | Positive synthetic component | Exact byte-string probability computed by finite-state DP while reusing lexical edges; not a general transformer speedup. |
| [compound_multiroute](../experiments/compound_multiroute/RESULTS_014.md) | **Provisional synthetic** | One lexical decision reused in multiple reversible ID routes; top-8 offers **no saving** beyond top-1 in the experiment; original receipt **not** in GitHub and local source differs. |
| [compiled_byte_matching](../experiments/compiled_byte_matching/RESULTS_015.md) | Positive synthetic component | Explicit reusable immutable vocabulary trie speeds repeated large-vocab byte-path matching, but **regresses at eight tokens**; not an LM inference speedup. |
| [compound_snapshots](../experiments/compound_snapshots/RESULTS_016.md) | **Provisional synthetic** | Reusing one full-width lexical snapshot helps multiple top-k consumers but **slows a one-request consumer**; raw receipts uncommitted, reconstructed-source verification. |
| [compound_workflow](../experiments/compound_workflow/RESULTS_017.md) | **Provisional synthetic integration** | Multiple codecs consume one snapshot without rerunning lexical DP; constructed reversible tests only, older dependency source was locally reconstructed. |
| [stable_compound_rank](../experiments/stable_compound_rank/RESULTS_018.md) | **Tradeoff synthetic EXP018** | Opt-in exact-dyadic summation of frozen binary64 lexical scores yields stable k-prefixes and source-lattice reuse, but **0.688× sparse and 0.968× medium regressions**; dense 1.023× gain is modest. This is not exact logarithm, real Swedish sense correctness or LM speed. |
| [stable_score_reuse](../experiments/stable_score_reuse/RESULTS_034.md) | **Tradeoff synthetic EXP034** | Per-compilation frequency caching reduces dense atomic conversions **4,724→192** (−95.94%) with exact ranking parity, but full-compiler time improves only **1.003×**; sparse (0.993×) and distinct-frequency control (0.992×) regress. Original default unchanged; all 27 pairs and a post-run nonmedian-timing integrity amendment retained. |
| [exact_beam_insertion](../experiments/exact_beam_insertion/RESULTS_039.md) | **Opt-in dense component EXP039** | Replacing repeated exact per-state sorting with stable ordered insertion yields **4.7406× dense** full-compiler speedup; **sparse 0.9634× and distinct 0.9690× regress**. Entire exact lattice/score/byte evidence equal, original 27 pairs retained, default unchanged. |
| [exact_score_floor](../experiments/exact_score_floor/RESULTS_044.md) | **Negative synthetic EXP044; not promoted** | Strict exact score-floor admission saved representative ranking-key operations **970→849**, but gained only **1.0298×** full dense compilation versus EXP039, failing the preregistered **1.05×** threshold. Original 27 timings/implementation archived, source candidate reverted; distinct-frequency 0.9905× regressed. |
| [exact_prefix_keys](../experiments/exact_prefix_keys/RESULTS_046.md) | **Opt-in dense EXP046; sparse regression** | Reuse accepted exact structural rank-key prefixes and allocate paths after complete key admission: **1.8880× dense** speedup over EXP039 ordered, exact full public parity; **0.9636× sparse regression** prevents default promotion. All 27 timing pairs and original source SHA256 preserved; no real Swedish/LM claim. |
| [route_session](../experiments/route_session/RESULTS_019.md) | **Tradeoff synthetic EXP019** | Read-only scoped word/codec cache saves 75% of repeated encoder/decoder calls; deliberately CPU-expensive codec reaches 2.269×, but **cheap repeated codec regresses to 0.853× and cold single use to 0.577×**. Actual focused GitHub run + complete 9-pair timing receipt; no real-language/LM-quality claim. |
| [policy_lattice_reuse](../experiments/policy_lattice_reuse/RESULTS_020.md) | Positive component with cold tradeoff | EXP020 reuses exact lexical edges and score atoms across policies: 1.63×/3.24×/10.08× warm synthetic speedups, but sparse first use regresses 0.954×; no model/Swedish gain. |
| [real_codec_routing](../experiments/real_codec_routing/RESULTS_021.md) | Measured real-codec synthetic-data tradeoff | EXP021's actual SentencePiece BPE/Unigram reduce callback counts 75% but not wall-time meaningfully; BPE 1.012×, Unigram 0.954×; both cold regress; no accepted compound path or LM-quality evidence. |
| [compiled_route_depths](../experiments/compiled_route_depths/RESULTS_023.md) | Positive repeated-routing / cold-negative synthetic tradeoff | EXP023 compiles one full validated lexical route and reuses complete k=1/3/8/16 public results: actual synthetic-trained BPE/Unigram 1.167×/1.096× repeated speedups but 0.511×/0.480× cold regressions; no chosen compound or LM gain. |
| [competitive_codec_routes](../experiments/competitive_codec_routes/RESULTS_024.md) | Synthetic true codec-savings and cold-latency tradeoff | EXP024: genuine SentencePiece BPE synthetic test forms yield 3–4 accepted decoder-verified compound routes; all EXP012 adaptive counts match public k1, k16 adds none. Prepared repeated k-routing improves 1.48–1.58× while full one-shot lexical routing costs ~13–16× ordinary encoding; no natural Swedish or causal LM result. |
| [one_shot_routes](../experiments/one_shot_routes/RESULTS_025.md) | Positive shallow one-shot routing / costly vs ordinary encoding | EXP025 tests the existing route_word(k1/k3) against unnecessary eager top16 snapshots: 1.172–1.195× lower latency at k1 on 93 authored synthetic words, exact 744/744 public parity, but direct routing still costs ~14–17× ordinary SentencePiece. No generic dense-tie proof or generative model gain. |
| [lexeme_weight_reuse](../experiments/lexeme_weight_reuse/RESULTS_026.md) | **Negative synthetic EXP026** | Two pinned two-core runs of eager `log1p` score caching failed the predeclared 1.05× gate (1.001–1.036×), while cold construction regressed ~10%; default DP restored. A separate lazy public lexical-score inspector remains opt-in with no measured downstream benefit. Historical failures and 180 raw observations retained. |
| [bounded_ranking_buckets](../experiments/bounded_ranking_buckets/RESULTS_027.md) | **Opt-in dense synthetic EXP027 with regressions** | Stable bounded insertion of competing lexical DP paths achieved **6.086×/6.072×** on dense authored scenarios, but sparse/unknown/Unicode and default-adoption gates regressed; the old default implementation remains unchanged. No real Swedish, trained tokenizer or LM speed claim. |
| [adaptive_compound_ranking](../experiments/adaptive_compound_ranking/RESULTS_028.md) | **Negative mixed synthetic EXP028** | Three pinned 3-arm runs: 5.632–6.078× dense wins, 1.344× amended unknown-fastpath improvement, but sparse/Unicode ~8–9% regress in all three. Predeclared adaptive no-regression guard failed; 405 raw samples/6,576 output checks kept, reusable strategy+decision evidence exposed without a second source scan. |
| [prepared_lexical_reuse](../experiments/prepared_lexical_reuse/RESULTS_031.md) | **Tradeoff positive component EXP031** | Build original conservative snapshot plus public source diagnostics from one lexical traversal instead of two. Exact matched two-pass speedups 1.604–1.977× on sparse/dense/Unicode/unknown fictional cohorts, 456 source callbacks saved, 440 public equalities, 108 raw timing samples. Original snapshot-only remains cheaper when diagnostics are unnecessary; full ranked evidence provenance cannot be proved from structure alone. |
| [streaming_bucket_promotion](../experiments/streaming_bucket_promotion/RESULTS_030.md) | **Tradeoff synthetic EXP030** | Original 8-path promotion failed a preregistered 90%-of-bounded speed guard (81.4%); amended 4-path promotion passed a separate precommitted guard (92.0%), with 5.612× dense, 1.059× sparse, 1.061× Unicode, 1.591× unknown and 1.113× independent fictional overlap control. All 405 original timings and 7,776 exact outputs retained. Explicit opt-in; default and earlier studies unchanged. |
| [context_reuse](../experiments/context_reuse/RESULTS.md) | **Tradeoff synthetic unnumbered study** | Explicit one-document word/index and compiled reviewed-template reuse: 247.231× repeated fictional mention lookup and 25.313× multi-mention template rendering. **Cold document construction regresses to 0.904×**. Separate seven-pair original receipt, no Swedish/WSD or LM-quality claim. Original `PROTOCOL.md`/`RESULTS.md` are retained without invented numbering. |
| [context_set_reuse](../experiments/context_set_reuse/RESULTS_032.md) | **Tradeoff synthetic EXP032** | Public immutable WSD context sets reuse four prepared source-feature sets. The **primary build-inclusive gate failed (1.0396×)** and first replication achieved 1.0049×; 3/7 complete build-inclusive replays exceeded 1.05×, and **7/7 one-off runs regressed**. All 378 timing observations preserved; do not promote as default or claim real Swedish accuracy. |
| [mention_source_index](../experiments/mention_source_index/RESULTS_037.md) | **Positive opt-in component EXP037; cold one-off regression** | One indexed source traversal enables 128 prepared fictional mentions with **8.7276×/6.2548× cold batch gains**, while **one-off construction regresses to 0.3562×/0.2975×**. Full public evidence matches; 108 original timings preserved, no real sense labels. |
| [compact_context](../experiments/compact_context/RESULTS_042.md) | **Positive opt-in EXP042; cold-one tradeoff** | Compact source vocabulary and exact nine-feature Jaccard preserve **512/512 pair vectors** per seed, improving cold repeated batch **2.9446×/2.8200×** and warm **3.5110×/3.3675×**. **One-off 0.9219×/0.9165× regressions** remain; 108 official observations and 540 separate incidental timing values retained, no automatic source construction. |
| [compact_source_pair](../experiments/compact_source_pair/RESULTS_045.md) | **Positive opt-in EXP045; cold-one regression** | Reusing an exact source-pair common vocabulary across 256 pairs × four consumers yielded **5.4164×/5.1047× cold multi-use** and **5.3680×/5.1119× warm** in independent seeds with complete 512-vector parity per seed. **One cold pair 0.9641×/0.9592× regressed**. All 108 original observations retained; no implicit global cache or semantic accuracy claim. |
| [projected_source_pair](../experiments/projected_source_pair/RESULTS_049.md) | **Negative synthetic EXP049; no API promotion** | Exact preprojected missing-vocabulary features preserve complete nine-vector evidence, but **all six cold 256-pair comparisons regressed (0.7809–0.8078×)**; all six one-off checks also regressed. **324 original raw timings** and an arithmetic-count erratum are preserved. Existing EXP045 comparator remains unchanged; no real Swedish/LM gain. |
| [context_intersection](../experiments/context_intersection/RESULTS_036.md) | **Positive opt-in component EXP036; cold tradeoff** | C-level intersection on reusable immutable WSD context sets improves warm comparisons **1.4683×/1.4514×** and build-inclusive comparisons **1.5786×/1.5450×** across the two original hash seeds, preserving 512 exact feature vectors per run. **One-off controls regress (0.8519×/0.8162×)**, so no default promotion. Official 162 raw observations and 162 separate pre-rename observations retained; no semantic-accuracy claim. |
| [source_only_lexical](../experiments/source_only_lexical/RESULTS_022.md) | **Positive synthetic EXP022 cold component** | Avoids unused initial exact-dyadic ranking when several policies need one lexical source; 576/576 full reference outputs. Measured full cold source+3-policy speedups 1.1833×/1.8991×/4.3488× for sparse/medium/dense fictional inputs. Two separate 27-pair receipts, clean-checkout audit, no Swedish/LM gain. |
| [utf8_offset_reuse](../experiments/utf8_offset_reuse/RESULTS_038.md) | **Tradeoff synthetic EXP038; default rejected** | Reusing validated UTF-8 bytes improves ASCII/Swedish/mixed source construction (~1.08–1.12×), but multibyte-heavy gains **1.0417×/1.0430×** fail the precommitted 1.05× gate in both seeds. All 216 timings retained, no production default change. |
| [source_offset_crossover](../experiments/source_offset_crossover/RESULTS_047.md) | **Positive source-only EXP047, adoption pending** | Independent two-seed eight-class constructor comparison found **16/16 original no-regression/performance gates passed** (short empty ~1.001–1.018×; medium ~1.102–1.136×; long ~1.100–1.124×), preserving all **288 original timing samples** and a failed pre-timing fixture-control attempt. Current public `ContextDocument.from_text` remains unchanged; no neural/tokenizer-quality claim. |
| [reliability_guard](../experiments/reliability_guard/RESULTS_WSD004.md) | **Mixed fictional-signal WSD004** | Fixed provenance-aware abstention reduces shifted selected error 54.55%→13.04%, but **coverage collapses 44.00%→15.33%** and the 95% Wilson upper bound **32.13%** exceeds a 15% desired risk gate. Ordinary selected error **worsens 18.07%→19.23%** while coverage drops 55.33%→17.33%. The full 300-case original source receipt remains, without a real Swedish or statistical safety claim. |
| [swewic_evaluation](../experiments/swewic_evaluation/PROTOCOL_WSD005.md) | **Level 1 real Swedish source readiness, WSD005** | [Source audit](../experiments/swewic_evaluation/RESULTS_SOURCE_WSD005.md) validates SweWiC 2.0's 5,986 publisher pairs and CC BY-SA attribution; one dev:test duplicate leaves **999 exact-pair-clean / 997 router-eligible-clean** test pairs from original 1,000. No trained prediction, numerical Swedish sense quality or model promotion. |
| [swewic_context_baselines](../experiments/swewic_context_baselines/RESULTS_WSD006.md) | **Provisional Level 2 real Swedish pairwise WSD006** | Train-only deterministic contextual binary pair classifier with public reusable snapshot features reached **538/999 (53.85%)** on exact-pair-clean SweWiC test vs always-same **500/999 (50.05%)**; **paired exact p=0.1146**, **not statistically significant**. Separate synthetic source-reuse component: **2.33× cold / 4.07× warm** (128 fictional pairs × four consumers). No per-occurrence sense IDs, synonym expansion, compound labels or generative tokenizer quality. |
| [swewic_prediction](../experiments/swewic_prediction/RESULTS_WSD006.md) | **Independent provisional Level 2 WSD006** | Original SweWiC 2.0 train-only window-IDF cosine **542/999 (54.25%)** versus always-different **499/999 (49.95%)**, exploratory exact paired p≈0.000406; its seven-feature logistic scored 531/999. **All-abstain** selective 15%-risk policy (0% coverage). Source, frozen model identity and all 1,500 per-case predictions replay exactly; full Python object comparison initially failed due to tuple/list Wilson interval representation. No head-to-head significance versus the separate 538/999 WSD006 result, no per-mention sense IDs or generative tokenizer claim. |
| [swewic_feature_fusion](../experiments/swewic_feature_fusion/RESULTS_WSD016.md) | **Negative real DEV-only WSD016; no TEST scoring** | Train-only eight-feature word+character logistic used original verified SweWiC **4,486 TRAIN/500 DEV** pairs, a fixed 276/224 DEV calibration/audit split and **0.45** DEV-selected threshold. On 224 audit rows, same recall improved **23/111→54/111**, but different recall fell **106/113→69/113**, balanced accuracy **57.26%→54.86%**: preregistered +2pp gate **failed**. Full 500 DEV numeric predictions and all negative cases are archived; publisher TEST member unopened. |
| [swewic_recall_guard](../experiments/swewic_recall_guard/RESULTS_WSD015.md) | **Mixed real Swedish WSD015; not promoted** | Guarded DEV-only char-IDF cutoff **0.05→0.03** raised 999 clean test same recall **109/500→167/500**, but false-same matches **39→101**, specificity **92.18%→79.76%** and overall correct **569→565/999**. Original test already exposed; preserve negative paired **58 corrected/62 harmed**, no semantic equivalence or default promotion. |
| [swewic_lexical_exposure](../experiments/swewic_lexical_exposure/RESULTS_WSD020.md) | **WSD020 real-Swedish lexical-surface audit; no model promotion** | One original pinned 4,486 TRAIN/500 DEV/1,000 TEST SweWiC source read found **552/999** clean TEST pairs with neither exact NFC+casefolded observed focal spelling in TRAIN. Original WSD014 frozen character-context cosine scored **307/552 vs word-context 293/552** on those; **24/27** net char gains occurred among 547 pairs with different focal spellings. Char features encode *context*, not focus. All 1,500 source-ID Boolean exposure flags archived; no new model fit, no independent unseen lemma/sense evidence. Original exposure measured as WSD019 before unrelated WSD019 source-gap PR #104; [amendment](../experiments/swewic_lexical_exposure/AMENDMENT_WSD020_01.md) preserves original bytes. |
| [swewic_paired_comparison](../experiments/swewic_paired_comparison/RESULTS_WSD007.md) | **Exploratory post hoc real Swedish WSD007** | Same original 999 exact-pair-clean SweWiC cases, both frozen WSD006 models: **359 both correct, 179 nine-feature-only correct, 183 IDF-cosine-only correct, 278 both wrong**. Exact two-sided paired **p=0.87474**; **no head-to-head winner established**. Immutable public binary-evidence snapshots reuse the original caller-owned per-case index, but no speedup is measured. Oracle 721/999 is **not deployable**. |
| [binary_gold_reuse](../experiments/binary_gold_reuse/RESULTS_029.md) | **Tradeoff synthetic EXP029** | Explicit immutable original case-ID/gold evidence reused across independently prepared binary model snapshots. Original 999-case synthetic cold results: **1.111×** for four models, **1.387×** for eight, **1.550×** for sixteen, but a severe **0.521× regression for one model**. Four source-pinned complete timing receipts preserve **144 original paired rounds** and all adverse cold costs; no Swedish sense accuracy or language-model gain. |

**No experiment in this inventory demonstrates a newly promoted generative tokenizer with independently established real-Swedish improvements.** Performance numbers from different experiments, source distributions, word pools or token budgets are **not comparable** without a preregistered matched measurement.

## Outstanding evidence and source gates

The source-driven scanner identifies missing receipt/verification files, not proof that the contents of existing files are authentic. At the inspected `main` tree of 2026-12-14:
- `component_semantics`: full original EXP005 raw receipts not committed.
- `compound_multiroute`: original full performance receipt and standalone verification file not committed; complete clean-source replay remains outstanding.
- `compound_snapshots`: raw timed receipts and standalone verification file not committed; one case uses package-level `tests/test_compound_snapshot.py` rather than an experiment-local test.
- `compound_workflow`: no standalone original receipt or verification file committed; package-level `tests/test_compound_workflow.py` covers the new integration path, but original upstream dependencies were not tested from a byte-identical checkout.
- `contextual_senses`: standalone verification file not present; its report describes an independent auditor and locally run tests.
- `context_reuse`: seven-pair synthetic component benchmark and source-linked original receipt are present, but a separately named standalone `verification_*.json` file is absent. The 0.904× cold construction regression is retained.
- `reliability_guard` (WSD004): original 300-case fictional receipt and independent auditor are present, but an independent standalone `verification_*.json` record is absent; the ordinary selected-error regression and shifted Wilson risk bound remain explicit.
- `swewic_context_baselines` (WSD006): pairwise real Swedish predictions now exist, but **538/999** is an unconfirmed paired gain over always-same (exact p=0.114556), and cannot establish per-mention lexical meanings, source/lemma-disjoint generalization, or compound-tokenizer quality. The clean test excludes the known dev/test exact duplicate; original 1,000-case diagnostic remains separate.
- `swewic_prediction` (parallel WSD006): frozen train-only IDF and logistic predictions exist on real pairwise SweWiC data, but the selected-error safety rule abstains completely, and source/lemma-disjoint generalization is not established. Independent replay reproduced source/model/predictions and interval endpoints; the initial strict Python-object comparison failed due to tuple-vs-JSON-array representation. Results have not been compared per-case with the independently frozen nine-feature WSD006 method.
- `swewic_paired_comparison` (WSD007): the two WSD006 frozen per-case prediction sets disagree on 362 of 999 exact-clean test examples, with 183 vs 179 exclusive corrections and exact p≈0.87474. These models and their headline test scores were known **before** the comparison; this is exploratory, not a new independent test, semantic sense-ID model, or proof of deployable oracle routing. No latency gains measured for the new public evidence join.
- `binary_gold_reuse` (EXP029): the source-derived gold/ID index is explicitly opt-in. The original source SHA and every model snapshot match WSD007, but compiled preparation roughly doubles single-model cold latency. Its four repeated synthetic runs do **not** establish real-model inference throughput or memory savings; no default path was replaced.
- `swewic_evaluation` (WSD005): original publisher ZIP was audited externally with pinned checksums, but **no learned model** and no Level 2 Swedish sense prediction were evaluated. The numbered preregistration is the primary study; `RESULTS_SOURCE_WSD005.md` is a source-only report, not a primary semantic result. One dev:test pair must be excluded for exact-pair-clean test comparisons.
- `learned_sense_gate`: the numerical WSD002 shift experiment fails its risk target on IID and shifted tests; a model-selection receipt cannot be interpreted as a linguistic correctness guarantee.
- `sense_lexicon` (WSD003): the source-neutral graph and its separately benchmarked lookup index use only authored toy senses, not a rights-qualified Swedish lexical resource or independent held-out contextual evaluation. Its direct-synonym policies do not solve the WSD002 risk failures.

The real Swedish data gate is **not** bypassed by any of these synthetic achievements: [data-index issue #446](https://github.com/Hugloss/data-index/issues/446) and [data-acquisition issue #562](https://github.com/Hugloss/data-acquisition/issues/562) require source identity, original bytes, rights and annotation verification before real-word training. Unqualified original data and proprietary training rows must remain out of Git.

## EXP043 — Exact codec routing reuse across repeated batch occurrences

The independent [EXP043 experimental directory](../experiments/batch_codec_routes/)
provides an opt-in `CompiledStreamingRouteBatch` integration between
merged EXP033's immutable lexical batch and EXP023's complete decoder-verified
multi-depth route compiler. **No existing default tokenizer or router is
changed.** The new public `route_at(position, k)` and
`route_for_word(word, k)` reuse all full candidate IDs, original ranking,
known-word protection and exact UTF-8 output without repeating encoder
or decoder callbacks for duplicate exact surfaces.

Both successful exact GitHub checkout, 2-core Python 3.11.18 jobs compared
a cheap real byte-ID codec and **genuine SentencePiece BPE 0.2.1 C++ callbacks**
on the same authored fictional source, retaining **280 original raw timing
samples, 3,264 complete public route comparisons and all negative
controls**. Actual BPE repeated-work speedups ranged from
**1.181–1.182×** for dense ambiguity to **2.795–2.802×** for unknown words.
The **all-unique** BPE control regressed to **0.943×** in one seed:
the adapter remains opt-in, not a universal default.

Both BPE models had the same authored training text SHA and the same exact
public route digests, but the **original model-file hashes differed**
between jobs. The binary model files are not retained, so their recorded
hashes cannot be recomputed by the receipt auditor without the original
bytes. This limit, all other provenance pins, the two full raw receipts
and independent mutation auditor are documented in
[RESULTS_043.md](../experiments/batch_codec_routes/RESULTS_043.md)
and [component ledger](COMPONENT_BENCHMARK_EXP043.md).
These are reversible codec component results, **not learned real Swedish
morphology, word-sense accuracy or causal LM/vLLM inference improvements**.

## WSD010 — Conservative occurrence-local reviewed context cues

[The WSD010 controlled evidence directory](../experiments/anchored_cue_evidence/)
archives an opt-in standard-library evidence provider for exact original
word occurrences. A caller supplies reviewable, bounded directional phrase
cues and explicitly justified compound-suffix clues. The provider emits
original Unicode/UTF-8 cue spans, stops at punctuation and other same-form
focus occurrences, and delegates abstention to WSD001's unchanged
two-family/score/margin rule. WSD008 frames supply a separate structured
hypothesis source; WSD003 synonym edges and WSD009 complete-phrase
rewriting do not become automatically approved through cue matching.

The frozen original **29-rule/44-authored-case** comparison preserved
**42/44** correct meaning-or-abstention outcomes with occurrence-local
cues versus **28/44** with a deliberately weak whole-document cue
control; repeated-word contrast cases improved from **1/16** to
**15/16** and all **8/8** ambiguity cases abstained. Two digital-file
examples requiring a discontinuous `laddade hon upp` cue were
**not solved** and remain archived unaltered. Both seed-0/123 original
source-identified outcomes agree, but these tests were designed and
labeled by the same research author and cannot establish blinded,
independent Swedish accuracy, safe automated synonyms or general
metaphor comprehension. The separate public BENCH046 and BENCH050
challenge gold labels were **not** used to train or tune this rule
inventory. The original implementation and results were labelled
EXP050; it was administratively renamed WSD010 after discovery of an
independent concurrently preregistered root-disjoint EXP050 study.
The original commits and JSON data bytes remain verifiable.

[Original identifier/protocol amendment](../experiments/anchored_cue_evidence/AMENDMENT_WSD010_01.md),
[frozen WSD010 protocol](../experiments/anchored_cue_evidence/PROTOCOL_WSD010.md),
[full outcomes and failures](../experiments/anchored_cue_evidence/RESULTS_WSD010.md),
[seed-0 unfiltered original receipt](../experiments/anchored_cue_evidence/receipt_WSD010_seed0.json),
[seed-123 unfiltered original receipt](../experiments/anchored_cue_evidence/receipt_WSD010_seed123.json),
[independent Git-source auditor](../experiments/anchored_cue_evidence/audit.py)
and [public consumer API](ANCHORED_CONTEXT_CUES.md). No
production/trained-model promotion follows; source rights remain the
caller’s responsibility.

## WSD012 — Nonblind earlier-public BENCH046 stress against frozen WSD010 cues

The [WSD012 prior-public transfer directory](../experiments/wsd010_public_transfer/)
retains a **no-retuning** read-only evaluation of merged WSD010's 29
authored cue declarations against all **56** previously public
BENCH046 ambiguous-focus cases, including exact original codepoint/
UTF-8 offsets and all original negative abstentions. The model
predictor receives text, focus, occurrence and opaque ID **only**;
gold and rationale are scoring information, never input features.
No library implementation, original source, lexical labels or
approved synonym/phrase renderer was modified.

Only **14** challenge focus forms match the existing four reviewed
WSD010 surfaces, leaving **42 explicitly unsupported**. Full-cohort
meaning-or-abstention correctness was **19/56** vs **10/56**
always-abstain, with **12/14** supported-case correctness,
only **9/46** answerable selection coverage, **10/10**
required abstentions, and two missed supported digital-file/idiom
contexts. Complete original seed-0/123 prediction SHA256s match.
This is a **prior-public nonblind** stress check because those
examples were visible during original WSD010 development, not
a fresh externally annotated and source-disjoint test; 9/9
selected-only accuracy cannot be extrapolated to natural Swedish.

[Precommitted protocol](../experiments/wsd010_public_transfer/PROTOCOL_WSD012.md),
[complete raw outcomes and limitations](../experiments/wsd010_public_transfer/RESULTS_WSD012.md),
[original seed-0 receipt](../experiments/wsd010_public_transfer/receipt_WSD012_seed0.json),
[original seed-123 receipt](../experiments/wsd010_public_transfer/receipt_WSD012_seed123.json)
and [Git-source independent auditor](../experiments/wsd010_public_transfer/audit.py).
Do not promote a default semantic model, automatic sense substitutions,
transitive synonyms, generalized compounds, causal LM-quality or
production inference gain from these authored controls.

## WSD013 — Cues cannot acquire independent support from another source line

[WSD013 exact source-boundary research](../experiments/source_disjoint_cues/)
is a new **source-integrity and evidence independence** engineering
control on WSD010's public per-occurrence reviewed cue provider.
The original [WSD010](../experiments/anchored_cue_evidence/) and
[WSD012](../experiments/wsd010_public_transfer/) source and
predictions remain immutable reference evidence.

A frozen 38-case first-party authored counterfactual source
compared original unchanged WSD010 before implementation against
stricter source boundaries and an opt-in `CueSpanAudit`
duplicate/competing-cue suppression adapter. Original source code
and complete baseline output SHA256s were recorded under two
hash seeds **before** the patch. WSD010 originally made
**10** unsafe selections across vertical separators, **7**
across punctuation or other nonwhitespace gaps, and **4**
additional selections caused by independently named but
source-overlapping cues. The corrected default preserved
**12/12** positive same-line cases and passed **38/38**
authored boundary checks. The opt-in strict adapter passed
**38/38** overlap-safety checks. Historical original WSD010
44-case and WSD012 56-case output digests remained identical.
All original and revised per-case predictions, source spans,
original byte offsets, independent source hashes and negative
outcomes are retained in four complete baseline/candidate receipts.

Connected original source spans are necessary but not sufficient
to establish **independence of semantic evidence**, and none of
these synthetic safety cases estimate natural Swedish WSD,
metaphor, compound-boundary or sense-specific synonym accuracy.
No original external source data or private question-bank content
was added. The original WSD001 score/margin thresholds,
WSD008 frames, WSD009 phrase renderer and WSD011 direct-only
synonym logic stay unchanged. Real lexical coverage and
source-adjudicated blind evaluation remain separate requirements.

[Original preregistration](../experiments/source_disjoint_cues/PROTOCOL_WSD013.md),
[full results](../experiments/source_disjoint_cues/RESULTS_WSD013.md),
[baseline full originals](../experiments/source_disjoint_cues/legacy_013_seed0.json),
[candidate full originals](../experiments/source_disjoint_cues/receipt_WSD013_seed0.json),
[independent original Git auditor](../experiments/source_disjoint_cues/audit.py)
and [public consumer guide](SOURCE_CUE_SAFETY.md). Do not
promote a trained semantic model or automatic synonym replacement
from these safety-only checks.

## WSD018 — Same-sense recall and false-positive tradeoffs in real Swedish WiC

[WSD018's original decision portfolio experiment](../experiments/swewic_binary_portfolio/)
compares eight **label-blind**, source-fingerprinted Boolean
combinations on the redacted original WSD014 publisher SweWiC
2.0 observations. The original 500 DEV/1000 TEST gold+Boolean
predictions and all source-fingerprinted original WSD014
model votes were archived before WSD018. No original publisher
sentence, external model, publisher weights or private corpus
was imported, and no new training/score threshold optimization
was performed.

The frozen DEV-only gate selected **the existing character-IDF
reference**, not any competing union, intersection or majority
policy. On the exact 999 clean test pairs, the character
reference was **569/999 (56.96%)**, union **567/999**, majority
**555/999**, intersection **544/999**, and unanimous agreement
**509/999 (906 selected; 93 abstained)**. Union improved
same-sense recall from **109/500 to 130/500**, but also increased
false positives from **39 to 62**. Its two net lost correct
answers are retained as a **negative outcome**, not optimized away.

The original 50/50 blended score uses the same fixed threshold
as the word and character components, making its Boolean
prediction algebraically equal to the majority vote;
unanimous vote selection equals original word/character
agreement. Three names here **cannot establish independent
linguistic knowledge**. Every original case and negative
abstention is retained under source-bounded case IDs and
full independently validated archives (compressed only to
avoid publishing large repeated case-log lines). This
historically observed real source does not establish a
blinded, source-disjoint test; real compound/metaphor/synonym
accuracy remains unmeasured by WSD018.

[Preregistered protocol](../experiments/swewic_binary_portfolio/PROTOCOL_WSD018.md),
[full original results](../experiments/swewic_binary_portfolio/RESULTS_WSD018.md),
[lossless seed0](../experiments/swewic_binary_portfolio/original_WSD015_seed0.json.xz.b64),
[seed123](../experiments/swewic_binary_portfolio/original_WSD015_seed123.json.xz.b64),
[independent auditor](../experiments/swewic_binary_portfolio/audit.py)
and [consumer API](BINARY_VOTE_PORTFOLIO.md).

## WSD021 — Mention-local context frames and repeated identical-word evidence

[WSD021 original vs corrected WSD008 source isolation](../experiments/mention_local_frames/)
is an opt-in **source-evidence correctness** update, not a learned
morphology, word-sense or paraphrase model. WSD008 reviewed
`ContextFrameIndex` matching previously allowed a cue,
blocker or bounded ordered anchor to cross another occurrence
of the focus word in the same punctuation-free source stretch.
Unlike WSD010 per-occurrence cues, frame evidence might be
attributed to the wrong mention or be suppressed by a
different occurrence's negative context.

The WSD021 protocol, exactly 36 first-party-authored
reviewed `(source, focus, occurrence)` assertions and
seven explicit frame rules were frozen **before**
the baseline or candidate source code changes.
The unchanged original WSD008 first two-seed run
[#49480578458](https://github.com/Hugloss/tokenizer-engine/actions/runs/49480578458)
made **22/36** correct reviewed source-local matches:
**9** false borrowed matches, **4** false conflicts,
**1** false blocker veto. Two original full source
prediction receipts and exact Git code SHA are preserved.

The corrected WSD008 `_ordered` refuses to skip across
a casefold-identical original focus and `_window`
stops before the next/previous focus when assembling
required cues or blockers. All **22 previously correct**
source controls were preserved; candidate
[#49480865254](https://github.com/Hugloss/tokenizer-engine/actions/runs/49480865254)
returned **36/36** reviewed matches and passed **204/204**
focused WSD008/WSD010/WSD013/WSD019/phrase/synonym
test executions across independent hash seeds 0/123.
All 36 old and new exact source, byte-offset, frame and
reason outcomes remain available in four original
source-fingerprinted files.

This correction does not change original Swedish
sense-fusion family thresholds, WSD009 whole-phrase
rendering, the WSD011 direct-synonym graph, trained
WSD014–WSD018 predictors, or any compound
semantic inventory. These 36 purpose-authored
cases are **not** linguistically blind/source-disjoint
Swedish text and cannot estimate real compound
meaning, metaphor recognition, synonym correctness
or calibrated LLM inference reliability.
Original source-independent audit and negative
receipt corruption checks qualify source integrity,
not publisher-gold accuracy.

[Pre-registered protocol](../experiments/mention_local_frames/PROTOCOL_WSD021.md),
[full results](../experiments/mention_local_frames/RESULTS_WSD021.md),
[old original seeded evidence](../experiments/mention_local_frames/legacy_WSD021_seed0.json),
[corrected complete comparison](../experiments/mention_local_frames/receipt_WSD021_seed0.json),
[independent source auditor](../experiments/mention_local_frames/audit.py)
and [consumer guide](CONTEXTUAL_FRAMES.md).

## How to explore and qualify evidence locally

The inventory is read-only and has no model or network dependency:

```bash
python tools/research_ledger.py
python tools/research_ledger.py --json
python tools/research_ledger.py --require-reviewed   # exits 2 on a new unreviewed experiment
```

The test planner is **dry-run by default**, prints the exact per-experiment import path and command, and creates a separate subprocess for each selected suite. This specifically avoids test module collisions from names such as `test_audit.py`.

```bash
python tools/verify_experiments.py
python tools/verify_experiments.py --study compiled_byte_matching
python tools/verify_experiments.py --study compiled_byte_matching --run --hash-seed 0
python tools/verify_experiments.py --study compound_snapshots --run
```

The `compound_snapshots` package-level fallback is explicit and source-checked, not a heuristic import of an arbitrary test. WSD003 and EXP019 each have both experiment-local audit tests and package-level semantic/API tests: inventory and explicit test plans must keep both visible. A completed run reports discovered test count, actual skips, exit code, bounded output and selected two-core affinity. **Any failure, zero tests or skipped tests prevents a clean PASS.** If the complete suite is requested, external optional dependencies may still be missing; failure is retained, not relabelled.

The repository-wide package checks remain separately documented by the root [AGENTS.md](../AGENTS.md): `PYTHONPATH=src python -m unittest discover -s tests -v`. The current inventory checks and synthetic regression tests are **not** a substitute for running this complete suite, clean source history verification, external data audit or model training.

## Adding new experimental cycles

Freeze hypotheses and exact source identities **before** fitting. Record data edition/rights, train/validation/test isolation, budgets, seeds, complete negative results, path/byte-offset reversibility and exact receipts. Use new unique EXP numbers when possible, but preserve historical collisions exactly. Add a **new directory-keyed review** only after reading its protocol, results and limitations. A new experiment appears as `unreviewed` until then; don't silently classify it based only on filenames.

Reuse expensive derived structures **explicitly** (compound decisions, frozen compound snapshots, codec-bound route sessions, byte-prefix matchers and finite-state probability tables); expose original inputs and intermediate states for independent review. Benchmark cold build cost, warm repeated reuse and regressions separately. Treat expected non-worsening minima within a policy as mathematical inequalities, not proof of superior learning. If an experiment needs additional linguistic knowledge or causal autoregressive context, treat that as a separate identified source of information, not something a pooling architecture can invent.

## EXP040 — Full original-document byte offsets, source arithmetic study

[Research protocol](../experiments/ordinal_utf8_offsets/PROTOCOL_040.md),
[canonical results](../experiments/ordinal_utf8_offsets/RESULTS_040.md)
and [component ledger](COMPONENT_BENCHMARK_EXP040.md) compare the current
`ContextDocument.from_text` to an experimental, source-identical
UTF-8 length recurrence using `ord(char)` rather than encoding each
character again. Four frozen authored source cohorts, two independent
hash seeds and complete original fields passed with 1.0753–1.1640×
full-constructor gains; **all 144 original timing values** and the
separate historical pre-renumber record are retained. The independent
auditor pins code/source/job/raw identities.

The ordinal variant is different from **EXP038's failed multibyte
byte-lead scan**. Do not retroactively label that study successful.
This is constructor engineering, not real Swedish semantic understanding,
new token savings, learned tokenizer quality, language-model loss or
production inference. The concurrent EXP039 exact-beam experiment is
independent; the administrative study-ID correction is explicit in the
original protocol and research receipts.

## EXP047 — Source-coordinate crossover down to empty and single-word inputs

[Separate fixed protocol](../experiments/source_offset_crossover/PROTOCOL_047.md),
[complete original source/receipt results](../experiments/source_offset_crossover/RESULTS_047.md)
and [component ledger](COMPONENT_BENCHMARK_EXP047.md) follow EXP040
with **eight newly authored** empty-to-long Unicode source classes.
The experimental ordinal UTF-8 byte-width loop passed all **16/16**
independent frozen length-class gates under two hash seeds; every
byte offset and full source index matched, with **288** full-loop
nanosecond timings and an independent corruption auditor.

This is not a license to rewrite EXP040's or EXP038's original measured
results. Near-neutral empty/single-character observations do not prove
a statistically significant improvement for tiny sources. Repeated
construction of the same text warms caches, and the synthetic
source does not measure real Swedish classification, compound
segmentation, memory, tokenizer learning or production LLM latency.
Promotion of the default `ContextDocument` requires a separate small
patch and an **independent legacy encoding oracle**, not equality with
a second implementation of the same ordinal formula.


## EXP051 — Swedish spelling-variant candidate evidence

[Protocol](../experiments/spelling_variant_evidence/PROTOCOL_051.md), [results](../experiments/spelling_variant_evidence/RESULTS_051.md), [receipt](../experiments/spelling_variant_evidence/receipt_051.json) and [API guide](SPELLING_VARIANT_EVIDENCE.md) preserve a first-party authored 69-case diagnostic. The reusable `SpellingVariantIndex` retrieved 21/26 unreviewed variants, including Öhrnar/Örnar and W3xthuset/Vexthuset/Växthuset, versus 0/26 for normalized exact matching. All 28 exact controls retained their original lexical forms; 4/13 negative/ambiguous cases raised candidate evidence but none were automatically accepted (unsafe first candidate accepted all four). Five misses remain frozen. No independent Swedish gold, calibrated semantic or legal identity equivalence, downstream classification gain, or runtime speedup was shown.


## EXP052 — Swedish initial-sound evidence

[Protocol](../experiments/swedish_initial_sound/PROTOCOL_052.md), [results](../experiments/swedish_initial_sound/RESULTS_052.md), and [receipt](../experiments/swedish_initial_sound/receipt_052.json) extend EXP051 via a separate lower-priority initial j/sj/tj channel. On 61 fresh authored, rule-co-designed probes, variant retrieval rose from 0/24 to 21/24; all 23 exact word/identifier controls remained intact. Negative/ambiguous candidate coverage rose from 2/14 to 5/14, and guarded acceptance remained 0/14 (unsafe 5/14). Three unsupported forms remain visible. No pronunciation, independent Swedish gold, classifier or speed claim.


## EXP053 — Swedish ASCII spellings and missing diacritics

[Protocol](../experiments/swedish_ascii_variants/PROTOCOL_053.md), [results](../experiments/swedish_ascii_variants/RESULTS_053.md) and [receipt](../experiments/swedish_ascii_variants/receipt_053.json) preserve a new 63-case authored diagnostic. Opt-in digraph and missing-mark hypotheses compose unchanged EXP052 to retrieve 26/31 new variant queries versus 0/31; all 20 exact word/identifier controls preserved. Ambiguous/negative proposals increased from 2/12 to 3/12; no heuristic acceptance. Five unsupported cases remain. No independent Swedish gold, semantic entity equivalence, classification or speed result.


## EXP054 — Reusable contextual variant evidence for retrieval

[Protocol](../experiments/contextual_variant_retrieval/PROTOCOL_054.md), [results](../experiments/contextual_variant_retrieval/RESULTS_054.md) and [full per-document receipt](../experiments/contextual_variant_retrieval/receipt_054.json) compare exact vs ungated vs context-anchored weak variant IDF on caller-typed TRAIN vocabulary. In separate authored activity (24 queries) and parts (22 queries) cohorts, exact 14/24 and 14/22, ungated 22/24 and 19/22, contextual 21/24 and 18/22. All exact homophone and protected identifier controls held; contextual gating lost one no-context answer per domain versus ungated with no abstention gain. Three conflicting context/identifier failures persist in all arms. No independent classification gold, calibrated probabilities, entity identity or speed claim.


## EXP055 — Typed source-to-document support and agreement tradeoff

[Protocol](../experiments/variant_source_agreement/PROTOCOL_055.md), [results](../experiments/variant_source_agreement/RESULTS_055.md), [receipt](../experiments/variant_source_agreement/receipt_055.json): reusable document postings expose unioned candidate alternatives for each distinct typed query source. Experimental all-source agreement on fresh authored activity/parts cohorts improved overall 16/20→18/20 and 17/20→18/20, correct abstention 3/7→7/7 and 6/9→9/9, while losing two noisy answerable cases in each domain. Exact-only agreement has no net gain. No default promotion, statistically independent evidence, real classification gold, or timing claim.

## WSD014 — Train-only character-context accuracy on SweWiC 2.0

The new [real Swedish WiC result](../experiments/swewic_char_context/RESULTS_WSD014.md)
extends WSD006 with a *predeclared* train-only Unicode character 3–5-gram
context IDF cosine. Repeating the unchanged WSD006 baseline gave 542/999
(54.25%) correct on exact-pair-clean test. Character IDF gave **569/999**
(56.96%), while a fixed 50/50 word/character blend gave 555/999 (55.56%).
The exact paired character comparison corrected 60 baseline errors and
introduced 33 new ones (net +27, exploratory p≈0.006695).

**Positive and negative observations are inseparable.** Character IDF
identified only 109/500 same-sense pairs while correctly identifying
460/499 different-sense pairs. The test corpus had already been used by
WSD006/WSD007, so this is not independently unseen confirmation.
Furthermore binary same/different usage does not establish compound
compositionality, figurative interpretation or grammatical synonym accuracy.

The frozen [WSD014 protocol](../experiments/swewic_char_context/PROTOCOL_WSD014.md),
[numeric receipt](../experiments/swewic_char_context/receipt_WSD014.json),
[complete 1,500 decisions](../experiments/swewic_char_context/receipt_WSD014_cases.json),
[no-network auditor](../experiments/swewic_char_context/audit.py), and
[two-run verification](../experiments/swewic_char_context/VERIFICATION_WSD014.json)
qualify it as `real_pairwise_provisional` with `model_promoted=false`.
Original publisher text, publisher metadata rows and trained weights
are not retained. The next unblocked semantic research target is a new
rights-reviewed, truly independent test set with same-sense recall and
abstention measured; do not retune against the already viewed 999 cases.


## EXP056 — Six-view trainable neural fusion

[Protocol](../experiments/six_view_neural_fusion/PROTOCOL_056.md), [results](../experiments/six_view_neural_fusion/RESULTS_056.md), [summary](../experiments/six_view_neural_fusion/receipt_056.json): six parallel learned branch projections and shared softmax classifier trained on 600 first-party authored probes, with three seeds and nine arms per task. Activity 58.73% BPE → 88.89% full; parts 29.37% → 71.43%; sense 85.42% → 100%. All-view linear beats full on parts (73.02%) and dropping BPE helps both classification domains. Full parameter budget is larger than BPE-only; synthetic co-designed lexical evidence, not independent gold. All seed-level predictions preserved, no default promotion or production classifier claim.

## WSD015 — Do not trade semantic equivalence safety for recall without evidence

The [frozen DEV-only recall guard](../experiments/swewic_recall_guard/PROTOCOL_WSD015.md)
applied the unchanged WSD014 character context model to original
SweWiC 2.0 pair labels. It selected a lower cutoff **0.03** (prior 0.05)
after a preregistered 21-point DEV cutoff grid and a DEV minimum
negative specificity, accuracy-loss and TP gain guard.

On the original **999 exact-pair-clean real Swedish** TEST, the
candidate increased same-sense TP **109→167** (recall 21.8→33.4%)
but also increased false same-sense matches **39→101**, reducing
different-sense specificity **92.18→79.76%** and overall correct
**569→565**. Exact paired p≈0.784; the DEV 80% specificity guard
**did not meet its threshold on TEST**. No production model promoted.

The [full results](../experiments/swewic_recall_guard/RESULTS_WSD015.md),
[numeric receipt](../experiments/swewic_recall_guard/receipt_WSD015.json),
[1,500 complete decisions with DEV numeric scores](../experiments/swewic_recall_guard/receipt_WSD015_cases.json),
[independent auditor](../experiments/swewic_recall_guard/audit.py) and
[policy API guide](RECALL_GUARD.md) preserve this as a positive-class
recall gain but **negative overall/safety tradeoff**. The previously
viewed SweWiC test is exploratory; no actual compound meaning, idiom,
metaphor or synonym precision was measured.

## WSD017 — Calibrated same-sense certainty does not guarantee audited precision

The [WSD017 source-free study](../experiments/positive_equivalence_gate/RESULTS_WSD017.md)
used only 500 original previously audited WSD015 **DEV** scores
and no publisher TEST rows, words, contexts or private records.
The deterministic 300/200 source-ID partition admitted a positive-only
cutoff 0.15 on calibration (14/16 correct, **87.5% selected precision**)
instead of baseline 0.05 (30/39, 76.92%).

The separately held 200 DEV audit cases showed an important **negative**
transfer: both policies had exactly **76.92% selected precision**
(20/26 vs 10/13 correct), while stricter cutoff halved predictions
and same-sense recall 19.8%→9.9%. The frozen >=10pp audit gain
criterion failed. This rejects automatic synonym expansion from a
similarity cutoff and preserves the distinction between *abstention*
and incorrectly asserting a different meaning.

[Source/redacted original receipt](../experiments/positive_equivalence_gate/receipt_WSD017.json),
[complete DEV decisions](../experiments/positive_equivalence_gate/receipt_WSD017_cases.json),
[independent audit](../experiments/positive_equivalence_gate/audit.py),
[source-independent policy](../src/tokenizer_engine/positive_only_gate.py).
Historical DEV labels were already viewed; this is exploratory
calibration transfer and **not** a source/lemma-disjoint Swedish
compound, metaphor, synonym or language-model accuracy benchmark.


## EXP057 — Input-conditioned pair fusion and exact representation collisions

[Protocol](../experiments/adaptive_pair_fusion/PROTOCOL_057.md), [results](../experiments/adaptive_pair_fusion/RESULTS_057.md), [summary](../experiments/adaptive_pair_fusion/receipt_057.json), [collision audit](../experiments/adaptive_pair_fusion/COLLISION_ANALYSIS_057.json): 264 authored pairs, 24 entirely held-out typed focus families, 33 fits. Accuracy BPE 70.83%, fixed 77.08%, adaptive gate 76.04%, matched residual 77.43%. Gate fails W3xthuset, confuses sound-alikes and contextual senses; two mixed-label identical feature groups imply at least five errors for *any* deterministic classifier on these 96 archived feature vectors. No default/model promotion, real classification, independent pronunciation gold or runtime claim. All failure cases retained.

## CHARREF001 — Character n-gram baseline for common-word evaluation

[Predeclared protocol](../experiments/char_ngram_reference/PROTOCOL_CHARREF001.md),
[fully replayable results](../experiments/char_ngram_reference/RESULTS_CHARREF001.md),
and [aggregate receipt](../experiments/char_ngram_reference/RECEIPT_CHARREF001.json).
On the unchanged 16 TRAIN / 24 VALIDATION first-party-authored SNI/parts
stress cohort, train-only 3–5-gram IDF cosine ties word-IDF at 10/12 per
domain, recovering unseen compound/synonym clear examples but wrongly
forcing a label in every underspecified case (0/2 correct abstentions per
domain). This is a material negative selectivity finding, not independent
Swedish generalization or a production model. Eleven Python-only tests
passed under each of three hash seeds in an exact-source local subset;
full native suites and authentic rights-cleared original data remain open.

## CHARREF002 — TRAIN-exclusive n-gram gate, with retained false-positive counterexample

[Preimplementation protocol](../experiments/char_ngram_specificity/PROTOCOL_CHARREF002.md),
[measured results and adversarial negatives](../experiments/char_ngram_specificity/RESULTS_CHARREF002.md),
and [full paired 24-row aggregate receipt](../experiments/char_ngram_specificity/RECEIPT_CHARREF002.json).
The preregistered character-gram exclusivity gate reuses frozen CHARREF001
TRAIN scores and accepts its selected class only if the query shares
at least one gram observed in no other TRAIN label. On the *same already
visible authored* 8/12 SNI-style and 8/12 parts-style cohorts, exact
correctness changes from 10/12 to **12/12 per domain**, including 2/2
abstentions; the original char reference was 0/2 on abstentions.
This is not independent generalization and no production challenger
was promoted. Postimplementation stress cases remain negative:
`bolaget erbjuder` can still falsely trigger the painting class
from class-exclusive boilerplate, while `axel` can lose coverage when
all observed grams are shared. 14 focused local tests passed under
each of three hash seeds (42 executions). Private real-original model
accuracy and full native suites remain unqualified.


## EXP058 — Learned shared lexical embeddings and representation ceiling

[Protocol](../experiments/siamese_lexical_embeddings/PROTOCOL_058.md), [results](../experiments/siamese_lexical_embeddings/RESULTS_058.md), [summary](../experiments/siamese_lexical_embeddings/receipt_058.json), [input evidence](../experiments/siamese_lexical_embeddings/INPUTS_058.json): 384 authored pairs, 120 fresh focus-family-disjoint tests and separate historical 96-case transfer. Exact scalar collision ceiling 115/120 to rich input 120/120, legacy 91/96 to 95/96. Learned full rich 81.67% fresh vs scalar/fixed 83.33%, context-only extension 84.17% and minus-sound 84.72% are exploratory. Full contextual score 30/60 across seeds; same-form dominance persists. Legacy explicit aliases improved but W3xthuset also solved by new scalar fit, no independent historical-test claim. 33 fits replayed; no production promotion or real classification evidence.


## EXP059 — Dedicated role-conditioned contextual compatibility

[Protocol](../experiments/role_context_metric/PROTOCOL_059.md), [results](../experiments/role_context_metric/RESULTS_059.md), [receipt](../experiments/role_context_metric/receipt_059.json): matched 513-parameter metric controls on 408 synthetic supplied-role pairs. Fresh 144-pair bag 50%, order 58.10%, exact signed overlap 75%, learned role 90.05%, learned signed role 91.67%. Signed role attains exact input ceiling 132/144 all seeds; 120/120 in-vocabulary, 24 OOV pairs per seed indeterminate on the representation. Caller-provided support/exclusion positions, not inferred natural semantics. Legacy contextual focus disjoint; no full parser, natural WSD/classification, default promotion or runtime claim.


## EXP060 — Learned raw contextual support/exclusion role spans

[Protocol](../experiments/automatic_context_roles/PROTOCOL_060.md),
[results](../experiments/automatic_context_roles/RESULTS_060.md),
[receipt](../experiments/automatic_context_roles/receipt_060.json),
[manifest](../experiments/automatic_context_roles/MANIFEST_060.json).
442 authored mentions, 156 held-out from 12 fresh focus families, 144
pair decisions reused across three seeds. Inference uses raw text and exact
focus span, not externally supplied cues. Conservative rule 216/468,
raw argmax 237/468, structured argmax 414/468, unbounded argmax 421/468
exact role/null decisions. Safe pair decisions 240/432, 273/432, 381/432,
385/432 against supplied oracle 432/432; raw oracle 360/432 due to OOV
abstention. Structured known-cue coverage 165/216, all emitted known pairs
correct. Explicit locality shows no improvement in this controlled set,
DEV thresholds do not improve TEST, repeated clauses and identical
support/exclusion cue extraction failures retained. Nine new fits and three
exact prior metric reconstructions per pass; two byte-identical passes and
full receipt audit. Template-co-designed scenario task, not independent
Swedish WSD, classification, or deployed model evidence.


## EXP061 — Factorized polarity and crossed mention layouts

[Protocol](../experiments/factorized_context_roles/PROTOCOL_061.md),
[results](../experiments/factorized_context_roles/RESULTS_061.md),
[receipt](../experiments/factorized_context_roles/receipt_061.json),
[manifest](../experiments/factorized_context_roles/MANIFEST_061.json).
990 authored mentions, 396 held-out and 384 pair decisions reused across
three seeds. Raw text plus target span only. Exact role/null structured
972/1188 → category-factorized 1188/1188; safe pair decisions 984/1152 →
1140/1152 (oracle). Explicit bounded scope outperforms unbounded refit
768/1188; identical scoped input across layouts is a construction control.
DEV-selected factorized cutoff drops to 756/1188 and 822/1152; hard guard
changes zero outputs. Known pair errors (12/648) persist with oracle in
one seed; OOV abstention leaves raw 924/1152. Hand-authored categories,
co-designed templates and topic reuse, no independent Swedish gold or
taxonomy accuracy. Exact legacy fit replays, three seeds, full rows,
negative results and audit preserved, no promotion.
