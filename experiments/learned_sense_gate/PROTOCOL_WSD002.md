# WSD002 — Learned family reliability and selective abstention (pre-fit protocol)

**Freeze date: 2026-12-14.** No fits, calibration or test results at freeze. This is a purely numeric/fictional *algorithm diagnostic*, **not** evidence of Swedish WSD, synonym precision, language-model perplexity or compound-tokenizer improvement.

## Goal
Learn which evidence families to trust before expanding a selected meaning. EXP012 and WSD001 retain original sentences and split sense selection from approved grammatical rewriting. WSD002 tests a **task-neutral, standard-library** learned family-weight selector with an independently tuned validation abstention threshold. It must not import classification-engine, overwrite merged EXP012/WSD001 evidence, or touch concurrently open compound-tokenizer PRs #13 and #15.

## Frozen synthetic evidence generator
Create exactly **400 train, 150 validation, 150 IID-test, 150 shifted-test** rows from fixed independent seeds (12021, 12022, 12023, 12024). Labels: `travel`, `demolition`, plus `None` for context insufficient. Each row has only fictional `EvidenceSignal(sense_id, provider, family, strength)` outputs from five families:
- syntax reliability 0.83 for clear labels (shifted test 0.56);
- lexicon reliability 0.72 (shifted 0.72);
- semantic reliability 0.65 (shifted 0.65);
- statistical reliability 0.60, with **three correlated providers sharing one family** (shifted 0.60);
- misleading/noisy reliability 0.30 (shifted 0.75).
Strengths fixed per family: 2.2, 1.8, 1.6, 1.5 and 2.1. An ambiguous row samples each family vote at random. Label allocation and generator randomness are frozen in fixture source before fitting. Test may be harder due to explicit distribution shift; keep failed predictions.

## Fixed algorithm and budgets
1. Train on **train-only**, excluding ambiguous rows from supervised cross-entropy, but retaining their counts in the manifest. Exactly **300** full-batch gradient steps, initial zero parameters, learning rate **0.5**, L2 weight penalty **0.1**, at most two CPU cores. One scalar coefficient per family, one bias per sense. Family features are capped input strength / 3.0, difference per sense; softmax over two meanings. No hyperparameter search, early stopping or test retuning.
2. **Equal-family baseline**: fixed weight +1.0 per family, zero biases, no fit; uses exactly the same family-collapse, input cap and validation policy.
3. **Validation threshold** chosen from `[0.50, 0.55, ..., 0.95, 0.99]` to maximize nonabstained validation support subject to **<=15% observed unsafe decisions** among selected, minimum **10 selected**, and at least two active evidence families. If no threshold qualifies, return **abstain all**, never relax the budget after seeing results. All missing or ambiguous golds counted unsafe when selected. The two arms independently select their threshold from the same validation cohort, no test observations.
4. Predict on both untouched IID-test and explicitly shifted-test with frozen model and frozen threshold. Preserve full per-row predictions, candidate probabilities, labels and explicit abstentions. Report correct/unsafe/coverage/accuracy at each split and arm.
5. The public library API must expose weights, feature-family ordering, per-sense scores, source provenance, unknown family handling, and threshold policy. Probabilities are *uncalibrated softmax scores*, NOT certified risk estimates or linguistic semantics. Unknown-only evidence must abstain. No auto-paraphrase or hidden synonym expansion.

## Negative, integrity and eligibility checks
- train/test/validation split mix-ups rejected by API; duplicate row IDs rejected; test labels never used in fitting or threshold selection.
- same-family three-provider vote stuffing cannot amplify evidence; malformed/NaN/Inf/boolean strength rejects, unknown sense rejects.
- shuffled training labels, all-noise, no-evidence, ambiguous and reversed-reliability shifted test retain negative outcomes.
- fixed two-CPU replay; separate focused tests for numerical stability, probability normalization, deterministic prediction, exact source hashes and receipt auditor.
- If the learned model does not beat the equal-family baseline on IID-test, record a negative result, no post-test hyperparameter changes.
- No real Swedish dataset or externally downloaded model is implied. A future study with independently licensed sentence contexts, genuine sense inventories and document/sense/source-disjoint splits is required before any model-promotion claim.

The existing WSD001 grammatical template guard remains the final authority to *permit* a rewrite, even after WSD002 selects a sense.
