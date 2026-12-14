# WSD004 — independent conflict-aware evidence abstention

**Status: preregistered before implementation and cohort evaluation.**
WSD001, WSD002 and WSD003 are frozen baselines. This is a task-neutral,
opt-in safety overlay on WSD002's already-selected `Selection`, *not* a
Swedish word-sense model or calibrated correctness probability.

## Failure to test

The completed synthetic WSD002 shifted cohort returned **36 incorrect out of
66 selected** decisions. Learned negative weights and out-of-distribution
family reliability may combine to produce unjustified high softmax
confidence. A threshold selected on validation does not guarantee test risk.

## Fixed algorithm and parameters

1. Collapse supplied `EvidenceSignal`s once to maximum strength **per
   declared (family, sense)**, capped at WSD002's 3.0 raw-score limit.
2. Expose read-only family strengths, excluded/unknown families, source
   identity, provider counts and per-family verdicts. Do not retain a hidden
   cache or re-read external source files.
3. Post-select gate `ReliabilityPolicy`: require at least **2 supporting**
   families; allow **0 opposing**; require each supporting family strength
   **>=1.0**, winning-sense margin **>=0.25**; fail closed for known-family
   ties/conflicts or any previously unseen family. By default ignore
   nonpositive model-weight families as evidence of *independent support*.
4. An existing WSD002 abstention remains an abstention. A veto must clear
   chosen sense and paraphrase without modifying the original source, raw
   learned prediction, context fingerprint or reviewed expansion templates.
5. The overlay never changes `FamilyModel.predict/select`,
   `tune_validation`, `route_learned`, or WSD002 receipts.

## Frozen diagnostic evaluation, no tuning on held-out data

- Fit WSD002 `fit_family_model` only to its existing 400 train cases.
- Tune only the original WSD002 threshold on the 150 validation rows.
- Apply **unchanged** learned selector and the fixed WSD004 policy to the
  original 150 ordinary-test and 150 shifted-test fictional cases.
- For each cohort report totals, baseline/guarded selected, coverage,
  incorrect among selected (gold `None` also unsafe), and selective error.
- Report reductions in *both* errors and accepted decisions; zero coverage
  is not a classification victory. Preserve negative results.
- Also test controlled contradictory family signals, duplicate providers,
  novel/zero strength families, model identity changes, ambiguous original
  content, Unicode and repeated mentions, and explicit renderer abstention.
- All numerical evidence here is authored pseudo-evidence, not a real Swedish
  corpus, syntax parser, causal tokenizer or source-disjoint semantic score.
- Standard 2 CPU affinity for reproducibility; no large training or hosted
  cryptography. Benchmarks must not claim speed without paired clocks.

A real-world qualification requires independently annotated rights-reviewed
Swedish sentences, family provenance, model outputs and grouped
source/lemma/domain-disjoint evaluation. Do not infer independence from
provider names.
