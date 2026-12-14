# WSD006 — preregistered real Swedish WiC prediction baselines

**Freeze before implementation and any test-set prediction.** Builds on the
WSD005 source-verified SweWiC 2.0 original ZIP (SHA256
`5fe7ec9bf38f643a52a8074b705febaf28eb303efed4554105b2a9fab0d487c1`),
Bouma 2023 / DOI 10.23695/cxtk-xe95. This is the first **real Swedish
prediction** experiment, not a supervised SALDO sense-ID classifier.

## Data separation, original source, and usage rights

Use the single original ZIP download in an **ephemeral test runner**, validate
exact original ZIP and all three member hashes with WSD005's
`inspect_publisher_zip.verify_zip`. Reuse the same in-memory source bytes;
never commit original sentences or lexical metadata. Test/dev copyright
CC BY 4.0, complete training/dev/test CC BY-SA 4.0 per publisher.

- Training: all 4,486 original pairs; **only train source text** may inform
  any vocabulary, document-frequency, gradient, regularization or training
  parameter.
- Development: original 500 pairs; **only dev labels** may choose thresholds
  and abstention cutoff. No fitting IDF/vocabulary on dev sentences.
- Original test: 1,000 pairs; preserve the full denominator, including the
  original exact dev/test duplicate (reported, not silently deleted).
- Primary inference: WSD005 `clean_test_case_ids`, frozen before modeling,
  **999 exact-pair-disjoint test pairs** (500 positive, 499 negative).
- Secondary router-compatible clean view: WSD005
  `router_eligible_clean_test_case_ids`: **997 test pairs**.
- Source leakage diagnoses: one dev/test duplicate (dev:4/test:455);
  train/test exact duplicate zero. Word forms may overlap; **not** a
  strict out-of-lemma or out-of-source generalization benchmark.
- Labels are binary literal `same_sense` / `different_sense`. Ignore
  `meta`, `idx`, `label` when constructing *model input* features.

## Fixed architecture comparison (no test-driven additions)

Evaluate all the following, **even if a technique regresses**:

1. **Majority**: training tie resolved as always `different_sense`.
   No exposure to train labels needed for the predeclared tie.
2. **Same surface**: predict same iff two focus strings compare equal
   under casefold. No learned parameters or test labels.
3. **Window cosine**: each occurrence extracts up to 6 immediately
   preceding and 6 immediately following casefolded Unicode words,
   *excluding the focus span*, scored with train-only IDF. Candidate
   positive cosine thresholds 0.00–1.00 in 0.05 increments chosen on
   **dev-only accuracy**, tie-break toward 0.5 then high threshold.
4. **Fixed-feature logistic**: train-only full-batch weighted logistic
   regression with exactly 7 predictors:
   `same_surface, window_cosine, unigram_jaccard, same_prev_word,
   same_next_word, window_left_overlap, window_right_overlap`.
   Include intercept. Fit with deterministic 250 epochs of full-batch
   gradient descent at learning rate 0.8, L2 regularization 0.01 on
   non-intercept coefficients; no tuning of epochs, features or penalty
   after seeing any held-out outcome. Use dev-only threshold grid
   0.05–0.95 in increments of 0.05; optimize accuracy with tie-break
   toward 0.5 then high threshold.

All algorithms standard-library-only; no external model/API, no external
test corpus or provider-derived sense IDs. Single CPU affinity restricted
to **2 available CPU cores** for replicability and memory overhead.

## Predeclared metrics and stop rules

For each baseline, report original full 1,000, exact-clean 999 and
router-compatible-clean 997 views: selected, errors, correct, accuracy,
coverage and confusion counts (TP, TN, FP, FN). All four baselines make a
binary prediction; if an individual prediction becomes unavailable, record
an abstention and keep original denominator rather than deleting the case.
Data quality errors fail closed. Report dev selected cutoff and dev accuracy
separately.

For logistic, also predeclare a selective abstention analysis: using dev
only, require >=30 accepted dev cases and empirical selected error <=15%
to select the broadest symmetric probability margin
`abs(p-0.5) >= m` for `m = 0.00, 0.05, ..., 0.45`. If no margin
qualifies, **abstain all**, explicitly record zero coverage. Under shift
train(Wiktionary)/test(SALDO), dev risk is NOT guaranteed to transport.
Apply frozen cutoff to both full and clean test, report selected risk and
coverage plus 95% Wilson bounds.

A model that underperforms the 50% baseline or cannot outperform a surface
baseline is a valuable **negative result**. Do not retrain or select models
using test labels. Predictions for all original 1,000 test cases and all
dev cases (case IDs + labels + predictions only, no publisher text) must be
archived with source/fit checksums and immutable replay/audit.

## Causal limits

A positive same/different score does not establish a sense-ID inventory,
Swedish semantic competence generally, trustworthy paraphrases, improved
compound tokenization, or LLM generation speed. The input pair represents
two contexts; it must not be rebranded as single-context WSD001/002/004
semantic prediction. Future stronger models, independent corpus families,
quality and latency tests require **new** preregistered experiments.
