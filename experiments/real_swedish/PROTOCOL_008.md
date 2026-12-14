# EXP008 — Real Swedish morphological segmentation with external lexical evidence

**Status: preregistered research protocol; no dataset bytes acquired, no fits and no quality claims.** The original study proposal was committed before fitting at `08c3518b5cee75d33fad64a6d6f9ec2ed0a2cd0c` and then renamed from EXP006 to **EXP008**, because concurrent PR #3 already owns EXP006 and PR #4 owns EXP007. This is a pre-data, pre-fit **nomenclature-only amendment**, not a changed hypothesis. Base is merged EXP005 `9bc6463aeb0b8eb8915d76887df535e6fa4f3ad6`. Any later amendments must record a reason and frozen commit before results are examined.

## Scientific question and boundaries

EXP005 supplied *oracle* component boundaries on fictional data. Its 32 fits did **not** show all-component pooling or positive component pairs outperforming strong controls for unseen parts. EXP008 moves to *real, manually reviewed Swedish word-formation annotations* and predictions of **boundaries from input text**, without oracle inference-time boundaries. It does **not** claim semantic understanding, Swedish word prediction, better compression, SNI classification or causal generative LM performance.

H1 (primary): in a strict **unseen-root** cohort, a tokenizer-engine learner trained on permitted training-only morphological boundaries plus training-only lexical teacher evidence improves **macro boundary F1** relative to an equivalently supervised tokenizer-engine learner without the external teacher. Unsupervised BPE/Unigram/Morfessor are necessary *reference baselines*, not equal-supervision causal controls.

H2: teacher-assisted learning improves exact segmentation on recombined known-root compounds over a training-only learned-boundary baseline. H3 (negative): fully unknown roots with no lexicon, orthographic or distributional evidence cannot be assigned reliable arbitrary semantics; EXP005's information limit remains. A positive H1/H2 is a *segmentation* result, not evidence that the components' meanings were recovered.

If available training resources cannot support H1's eligible denominator and causal teacher separation, record **not identifiable / not run**, not a substitute synthetic benchmark.

## Pre-fitting source review and rights gate

Canonical source-index ownership belongs to **Hugloss/data-index**; original-byte acquisition belongs to **Hugloss/data-acquisition**. The domain experiment's parse, splits, fitting and receipts belong to **tokenizer-engine**. This document contains source references for the preregistration, not a second editable dataset catalog.

Primary gold candidate: **CoDeRooMor v.01** (Volodina, Ali Mohammed, Lindström Tiedemann, 2021), DOI `10.23695/0t3q-jw74`; publisher date 2021-04-13. Publisher lists the 16,230-lemgram resource and the `CodeRoomor_v01_lemgramView.csv` and `CodeRoomor_v01_morphemeView.csv` files as CC BY 4.0. Publisher metadata frozen for review at `spraakbanken/metadata@07b4b5fdecb56d2117d9d4d0c80a2eb9b10bd2ef:yaml/lexicon/coderoomor.yaml` (Git blob `553931663c966634716f4484f469596205cf43aa`). Dataset landing page: https://sprakbanken.se/en/resources/coderoomor . Paper: https://aclanthology.org/2021.nodalida-main.18/ .

The paper's Table 5 shows word-form, morpheme segmentation, category pattern, lexical-root and mechanism fields, including compounds such as **adel-s-man**; do not treat paper excerpts as the schema of the downloadable CSV. The resource also contains derivations, roots and linking morphemes, not just compounds. Exact raw CSV headers, separator/encoding, original byte SHA-256, license notices, duplicate/sense counts and mapping of analysis to character-aligned boundaries **must be inspected and pinned before implementation or training**. No gold CSV was downloaded for this protocol. Preserve CC BY attribution when data is used; check the underlying essay/coursebook rights and output redistribution separately. Do not commit copied dataset rows, checkpoints or original corpora.

External lexical candidate: **SALDO morphology** (publisher-listed CC BY 4.0) and **Sparv SALDO-based compound analysis**, which relies on SALDO forms, word/POS frequencies and a fewer-parts preference. This analyzer must be evaluated as an **external teacher at its own cost**, with pinned model/tool and license; it must not be rebranded as our algorithm. Some CoDeRooMor identities are SALDO-linked and full words may already be present in SALDO. A teacher-assisted inference over such a word is an **in-lexicon** condition, not strict OOV generalization.

## Frozen split plan; do not evaluate on training words

Before any fits, load publisher bytes, verify SHA-256, enumerate all rows, review annotation mapping and report exact eligibility/exclusion counts. Retain the **complete inventory** even for ineligible words. Distinguish root lexemes, derivations, genuine compounds, linking-morpheme words, nonconcatenative analyses, ambiguous homographs/senses, and >4-morpheme items. No silent merging, normalizing or deleting of disagreements.

Normalize **only** a separately recorded NFC surface for identity/deduplication (never strip Swedish diacritics). Preserve original spelling for byte reversibility; UTF-8 byte offsets must be derived from exact Unicode character boundaries, not interchanged with code points. All duplicate normalized surfaces and all senses/analyses attached to them must remain in the same partition or be excluded where contradictory labels make exact segmentation undefined.

Build three distinct evaluation views before fitting:
1. **Surface-disjoint recombination**: no complete normalized test/validation surface appears in training, but roots may recur. This tests known-component recombination, not root novelty.
2. **Strict root-disjoint**: hash each annotated root identity with `SHA256("EXP008-root-partition-v1|" + root_identity)` to one of train [0,65%), validation [65%,80%) and test [80%,100%). Admit a word only if *all* its roots map to one bucket; mixed-bucket words are explicitly excluded from this cohort. Root identity includes reviewed canonical form/category. All split membership must be frozen before any scores. Verify pairwise zero normalized-surface and zero root intersections; report dropout, balance and coverage by formation mechanism. The strict-root experiment requires at least **50 eligible test compounds** and **50 eligible test root-lexeme / noncompound controls**; otherwise H1 is **not testable** here, with no ad hoc resampling to get a better result.
3. **Teacher-coverage stratification** of each view: known full word, unknown full word but some constituent forms known, unknown word and no constituents known. Independently detect and report teacher lexical coverage; do not call a teacher-known full surface "dictionary-disjoint." Actual strict teacher-*unknown* cohort may be empty; retain that negative feasibility fact.

Gold labels in validation/test are used **only for evaluation**, never construction of train dictionaries, teacher retrievals, synthetic augmentations, tuning or neural objectives. A model may receive a public external dictionary at inference only in a clearly separate **privileged teacher-assisted** arm, with its frozen contents and coverage audited. The main teacher-**student** arm may see only teacher annotations for **training words**, not gold/teacher analyses of validation/test words.

## Preregistered comparators and budgets

Use the identical fixed training words and surface inventory (not additional text from test words) for every non-privileged arm:
- `whole_word`: no segmentation; measures false positives on monomorphemic controls and invertibility.
- `char_lexicon_dp`: a simple train-only constituent dictionary / deterministic additive-cost dynamic-programming baseline with optional **separately scored** linking-s handling.
- `sentencepiece_bpe` and `sentencepiece_unigram`: official SentencePiece BPE and Unigram (not ad hoc approximations), **same** train-text exposure and budgets. Fixed vocabulary sizes **400, 800, 1600**, or report unavailable/infeasible exactly. Convert SentencePiece boundary markers losslessly to codepoint boundaries before comparison; remove virtual whitespace markers correctly. Do not identify subwords with linguistic morphemes by definition.
- `morfessor_baseline`: established Morfessor 2.0 trained on the same permitted surfaces, parameter defaults pinned. Record optional dependency absence as not run.
- `tokenizer_engine_supervised`: existing probabilistic segmentation machinery with training-only *human* boundary supervision, subject to its current allowed **1–4** segment-count API; report >4 coverage loss as an explicit denominator, not as failures on hidden excluded examples.
- `tokenizer_engine_teacher_train`: same architecture, seeds, training rows, optimizer, budgets and number of teacher exposures, augmented with **training-only independently generated** SALDO/Sparv boundaries. Compare against identically supervised student with shuffled/wrong teacher boundaries as a negative control.
- `saldo_sparv_teacher_inference`: frozen external teacher applied at evaluation time, a **privileged external-lexicon diagnostic**, not a fair no-dictionary baseline. Record abstentions/no analysis.

For teacher confidence calibration, architecture and auxiliary loss weight, use the validation cohort **only**, with the chosen grid frozen before scores are examined. Three neural seeds **11, 23, 37**. Two physical CPU cores / two numerical threads per fit, without GitHub Actions for heavy training. Pin source commit, package versions, vocabulary, teacher files and environment; never overwrite receipts.

If the teacher cannot produce training rows without accessing gold test labels, the teacher arms are **not run** rather than substituting gold at evaluation time. If the Python API in tokenizer-engine cannot represent >4 morphemes, keep that subset-specific limitation visible; do not retroactively alter EXP005 API/results.

## Metrics, controls and promotion

**Primary:** exact-token **macro boundary F1** on eligible *compound* words in strict-root-disjoint test; compare paired same-word rows and report per-seed deltas, support and a word-level bootstrap interval. Include **precision, recall, exact-word segmentation accuracy** and class-wise error breakdowns (compound / derivation / root word, CEFR level if available, words of 2/3/4/>4 parts, linking morpheme, length, ambiguity, in/out teacher lexicon). Include "never split" performance on noncompounds to detect excessive splitting. Report the full canonical denominator, exclusions and failing rows in aggregate; preserve negative deltas.

**Separate objectives:** model-estimated boundary NLL/calibration only when probabilities exist, UTF-8 reconstruction exactness, subword vocabulary size, token count/word, bits per character where legitimately measured, model sizes and CPU inference/training costs. A segmentation accuracy win **must not** be converted into a language-model perplexity or compression win. If a method abstains, report coverage and quality conditional on coverage separately.

Leakage checks: normalized surface, all annotated roots, sense variants, teacher full-word membership, source overlaps, model cache or lexicon built on test words, oracle boundary use at inference; unit tests for Unicode `åäö`, linking `s`, duplicate senses, unaligned/nonconcatenative morphemes, >4 counts and malformed source. Require an independent auditor to reproduce denominators and metrics from immutable per-run receipts.

**Promotion gate:** do not call a new tokenizer better without a reproducible positive strict-root held-out result with variance, no test-data leakage, teacher/method cost accounted for and a gain over relevant baseline(s); leave all unsuccessful experiments visible. This EXP008 protocol deliberately **does not** test causal next-byte / generative LM quality. That requires an independent later frozen task with strictly causal architecture and matched vocabulary + training tokens.

## Pre-execution status

- EXP005 merged and its negative findings preserved.
- Publisher dataset and literature metadata independently located; **original CSV bytes NOT acquired; no SHA-256 of originals**.
- Exact CSV fields and segmentation mapping **not verified**.
- No models fitted or evaluated, no baseline metrics and no performance claims.
- First required action after source retrieval: review full raw headers and a sample of morphology mappings, pin source identity and eligibility counts, then freeze an implementation commit **before** any fitting.
