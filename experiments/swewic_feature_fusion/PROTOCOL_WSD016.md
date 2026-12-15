# WSD016 — Train-only word+character context feature fusion for Swedish WiC

**Preregistration, 2026-12-15, BEFORE new model implementation or source execution.**
Starting main `ed8c88179b95186cfa74e7bd6b097f3282c98e80`. Independent WSD015 PR #97 already tests threshold-only
WSD014 character cosine; this study is a separate **feature-level, train-fitted**
candidate and will not touch WSD015 files or WSD014's historical code/receipts.

## Why this experiment is distinct

Prior verified SweWiC WSD014 char-context accuracy was 569/999 (56.96%) on
the historically reused test, with only 109/500 same-sense pairs correctly
recognized (21.8% recall). Its previous 500-row development trace shows
that all three already-discretized WSD014 votes say "different" in 417/500,
including **193 actually same-sense pairs**. OR-fusing these votes detects
at most 57/250 same cases on the 500-row development set. These are
**previously exposed labels** and a motivation for deeper feature evidence,
not a new independent heldout accuracy measurement or posthoc threshold claim.

## Frozen source and access boundary

- Original Gerlof Bouma / Språkbanken SweWiC 2.0 (2023), DOI
  `10.23695/cxtk-xe95`, publisher declares CC BY-SA 4.0;
  original ZIP SHA256
  `5fe7ec9bf38f643a52a8074b705febaf28eb303efed4554105b2a9fab0d487c1`,
  original train/dev member SHA256
  `d1fc3bcf3444d57132a11d12c065d23eb890c4cae1f3bdc241f533dbc3063ea7` /
  `42c7bf8deee24c2aa806fc40d5054a8d47d6fc9b5a73a8331d8f1ac7e356b9e7`.
- Download only this pinned public ZIP if available, verify archive SHA,
  member names/sizes and both train/dev members. Parse exactly
  **4,486 original TRAIN** and **500 original DEV** WiC pairs, **no test
  JSONL member read/parsing or test label scoring** in this experiment.
  Archive bytes technically include test member; no claims of physically
  isolating encrypted test bytes. Explicitly instrument a no-test-read
  control and include a boolean `test_member_parsed=false` in original receipt.
- Source/label rights and historical WSD005 audit remain unchanged.
  No publisher text/words, focus spans, model weights, custom lexical
  metadata, private learning-bank rows or raw source ZIP are committed.
- Exactly two CPU affinity cores and Python 3.11 for source-verified
  execution; no GPU or trained model downloads. Any failed acquisition
  must be retained as a **blocked source execution**, not a negative
  accuracy result.

## Frozen candidates and train-only model

- Reuse the **unchanged** WSD006 `ContextFeatureCompiler(train)`,
  train-only word-IDF and seven numerical contextual features,
  plus the **unchanged** WSD014 `CharContextCompiler(train,word)`'s
  symmetric character 3/4/5-gram IDF cosine as one **eighth** feature.
  Both compilations are performed only once. Exact document/focus
  Unicode/UTF-8 offsets and root source SHA identities stay untouched.
- Fit exactly **one new** deterministic full-batch logistic classifier on
  4,486 TRAIN feature vectors/labels with **250 epochs**, learning rate
  **0.8**, L2 **0.01**, bias unregularized, zero initial coefficients,
  stable input/feature order and numerically clamped logit [-40,40].
  No external NLP library, class resampling, labels from DEV/TEST,
  pretrained embedding, retraining or added threshold/candidate trials
  after first DEV results.
- Independent controls: (B0) original WSD006 train-only seven-feature
  logistic `fit_logistic(train,word)` at fixed **0.50** (a diagnostic
  fixed threshold, not claiming the original full-DEV-selected cutoff);
  (B1) original WSD014 char-IDF cosine at fixed **0.05**. Exact full
  500 DEV IDs/labels and both control decisions are retained.
- New fused classifier produces one probability per DEV source pair.
  The original 7-feature vector and character scalar are reused rather
  than rescanning the original source for every model.

## Frozen development split, threshold rule and outcome

- Before any new scoring, assign each original `dev:N` ID to
  `selection` or `audit` using the first 64 bits of
  `SHA256("WSD016-dev-calibration-v1|" + case_id)`; **60% selection /
  40% audit**. Never select subsets by gold label, fitted score, corpus
  source text or downstream test results. Require **>=100 same and >=100
  different** in each split; otherwise fail original protocol support.
- Choose one fused threshold on **selection subset only** from
  **0.25, 0.30, ..., 0.75** (11 exact grid values), by maximum
  `balanced_accuracy=(TPR+TNR)/2`; ties prefer greater TNR then
  **higher** threshold. Preserve *all eleven* selection confusion
  matrices and exact selection/both IDs digest; no test-set access.
- Freeze that threshold, then compute one-time **audit subset**
  confusion/accuracy/TPR/TNR/PPV/F1/balanced accuracy for B0/B1/new,
  with all original same/different cases in the denominator, plus
  paired net corrections/harm for candidate vs each baseline.
  Also report all 500 original DEV outcomes, but do not use full-DEV
  to optimize the candidate. A bootstrap or p value is exploratory,
  never a prospective heldout superiority claim.
- **Predeclared admission signal on the 40% DEV audit subset:**
  fused same-sense recall >= 40%, different-sense recall >= 60%,
  balanced accuracy >= `max(B0,B1)` + **0.02**, and no patient/source
  leakage. A FAIL is a fully documented negative result; do not promote
  to default or make hidden extra attempts. Even a PASS is a
  **development-only exploratory gain**, not a fresh/test generalization
  or a production synonym/compound meaning ability.
- Retain all original 500 DEV per-case gold booleans, B0/B1 decisions,
  fused score/decision, deterministic source and model-digest metadata,
  original reviewer caveats and all failed attempts in source-bound
  research evidence; no original sentences or fitted weights committed.

## Unit-test and compatibility gates

- Synthetic source-aligned train/dev `ReadSplit` inputs: identical
  source-coordinates/reversible bytes, train-only compilation, stable
  probability on same pair before/after gold-label permutation, features
  expose all eight source-derived components, deterministic full-batch
  training and frozen unchanging TRAIN IDF, strict malformed/empty input
  rejection, wrong split/fake document fingerprints, two hash seeds.
- Independent original DEV trace auditor recomputes all 11 selection
  confusion matrices, exact SHA256/decisions, chosen threshold,
  audit/full-DEV metrics, negative findings from archived numerical
  predictions. Never access or commit original publisher text.
- WSD014, WSD006 and original tokenizer standard-library regression
  controls remain unchanged; minimal short branch-only GitHub
  verification deleted before merge. No permanent heavy CI.

## Scientific limits

Original DEV and TEST corpora/labels have already been inspected by
WSD006/WSD014 researchers and may overlap in lexemes/source domain.
A cryptographic subdivision of **already-viewed DEV** is not a new
blinded independent evaluation. New analysis is exploratory and should
remain experimental regardless of outcomes. This remains binary
same/different word usage, NOT learned synonym equivalence, metaphor
interpretation, compound meaning, semantic paraphrase or tokenization
compression. A real deployable gain requires a new untouched,
independently reviewed source/lemma-disjoint Swedish test.
