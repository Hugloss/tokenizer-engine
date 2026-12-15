# WSD019 — Original SweWiC lexical-exposure and error-strata audit

**Frozen before implementation/source run:** 2026-12-15. Starting main
`1331b0388c84556cd4da8952b5ca8bbf7a76258a`. Existing WSD018 vote portfolios (PR #100) independently
study Boolean decision aggregation; this study audits **original
source-focused word-form exposure**, and MUST NOT edit their code.

## Research question and scientific guardrails

The WSD014 train-only word-IDF and character-IDF methods differ on
the original SweWiC 2.0 data. Their original full TEST predictions have
already been observed many times. Before improving semantic models,
determine whether performance differs when the focal original Swedish
surface was previously present in TRAIN and whether development
surface overlap can invalidate a claimed unseen-lexeme evaluation.

This is NOT a fresh held-out accuracy result, automatic synonym approval,
an independent unseen lemma source, or a new predictor. **No thresholds,
weights, model choice, feature vocabulary, test corpus or source labels
may be changed.** Preserve *all* case-level negative observations.

## Frozen original data/source and rights

Use the original Gerlof Bouma / Språkbanken SweWiC 2.0 ZIP, DOI
10.23695/cxtk-xe95, CC BY-SA 4.0, complete ZIP SHA256
`5fe7ec9bf38f643a52a8074b705febaf28eb303efed4554105b2a9fab0d487c1`,
verified original TRAIN/DEV/TEST members, source counts 4486/500/1000.
Use ONLY established
`experiments.swewic_context_baselines.evaluate.source_splits_once` to
verify and parse each member **one time** and return the already-pinned
original source audit. Download ZIP **once** for original audit; run all
stratification/scoring from parsed immutable ReadSplit objects.

Reuse original prior WSD014 (PR #92) redacted
`experiments/swewic_char_context/receipt_WSD014_cases.json` with
500 DEV and 1000 TEST IDs, gold Boolean labels and three fixed
original predictions. Independently validate original receipt via
`experiments.swewic_char_context.audit.audit_file` (see actual
signature); test source trace SHA256, exact alignment, fixed WSD014
original clean 999 cohort, original 997 router-eligible subset. No
new training or model evaluation.

Never commit original publisher sentences, focus strings, word lists,
source metadata, model weights, raw ZIP, per-lexeme hashes/digests,
private learning bank data or user/company descriptions. Archive only
original source IDs and **Boolean exposure flags** and full case-level
Boolean labels/predictions already present in prior redacted receipts,
plus aggregate confusion/correlation counts. Source/rights attribution
stays as in WSD005.

## Fixed source-only analysis (no labels in exposure construction)

For each exact original TRAIN `Focus.mention.surface`, construct a
private, runtime-only immutable set of
`NFC(mention.surface.casefold())` word forms. No inferred lemma,
spelling-variant, transliteration, synonym, stemmer or lexical resource
allowed. This is **exact normalized surface**, not Swedish lexeme/lemma.

For each DEV and TEST pair, derive:
- `train_exposure`: `both_seen`, `one_seen`, or `neither_seen`
  depending on membership of its original two normalized focus surfaces
  in TRAIN's original observed focus vocabulary;
- `within_pair_same_surface`: Boolean equality of those two observed
  forms, distinct from real semantic gold;
- `dev_any_seen`: Boolean whether at least one original focus form
  occurs in the original DEV surface vocabulary, reported for TEST
  only; this checks future exposure in development, NOT TRAIN.
- `router_both_compatible`: Boolean original focus word-router
  compatibility, never used to delete a case other than the already
  frozen clean/router view.

Never return the original vocabulary as part of the public output:
the private in-memory runtime object may own the forms but only
exposes explicit Boolean membership and aggregate cardinalities.
All 500 DEV and 1000 TEST rows receive a source ID/flag; zero
silently discarded cases.

## Frozen descriptive evaluation arms and support

Compare **unchanged** WSD014 original word-IDF cosine, char-IDF cosine
and fixed 50/50 blend decisions on:
1. original full TEST 1000, and primary exact-pair-clean TEST 999
   excluding the documented `test:455`;
2. primary clean 999 split by `train_exposure`, with exactly ONE
   unique assignment per original case;
3. primary clean 999 split by `within_pair_same_surface`;
4. primary clean 999 split by `dev_any_seen` (diagnostic source
   contamination);
5. DEV 500 split by train exposure as a secondary check.

For each stratum: exact n/same/different, TP/TN/FP/FN,
accuracy, both-class balanced accuracy (null if either class missing),
same-sense TPR and different-sense TNR (null if a class absent),
correctness delta char-minus-word, and paired
`both_correct/word_only_correct/char_only_correct/both_wrong`.
All groups with n < 30 or either class < 10 are explicitly **too
small for directional interpretation**, not removed from totals.
Report overall original result reproducibility:
clean 999 original word **542**, char **569** and blend **555**
correct. DEV original word **273**, char **285**.
Report original known dev:test exact duplicate only as the known
`dev:4/test:455`, never count it as clean.

**No preregistered win/loss or model-promotion gate:** this is source
coverage and error auditing only. Contrast the strata but do not
promote/exclude any model, tune any threshold, add unseen-language
claims, or compute a pseudo-improvement from posthoc exploratory
slices. Claims are descriptive; full source-verified original counts
and unsupported negative cases must be preserved.

## Unit & audit protocol

- Synthetic source-aligned ReadSplit samples with Unicode, accent,
  casefold, inflection distinctions, NUL codepoint offsets, pair
  reversal, and false-same versus false-different controls.
- Fail closed on altered original source SHA/member fingerprint,
  missing/duplicate original source IDs, changed WSD014 original
  Boolean receipt/test exclusions, invalid Booleans or case count,
  training-vocabulary poisoning from DEV/TEST, and any attempt to
  export rare word strings in receipt.
- Original run under CPython 3.11, **two CPU affinity cores**,
  PYTHONHASHSEED=0. One original publisher ZIP acquisition only.
- An independent **no-network/no-publisher** auditor replays every
  final group/confusion/paired count from source-ID/Boolean flags
  and already-redacted WSD014 original observed predictions; it
  cannot independently verify word-form memberships without the
  original publisher ZIP, and must state that limitation.
- Preserve full negative original counts and any acquisition/test
  failures; no permanent hosted Actions workflow. Source-only suite
  tests under hashseed 0/123 before one real original run; reconcile
  concurrently merged unrelated research without overwriting it.

## Interpretation

Original TEST labels have been repeatedly inspected by prior
WSD006/007/014/015/018 studies. Stratification by exact normalized
focal *surface* does NOT prove lemma, domain, semantic sense,
expression, source, or true new-distribution independence. It is
postexisting-test exploratory evidence of *why* fixed predictors
fail or succeed. Real compound, metaphor and safe synonym accuracy
requires new rights-cleared independently annotated and
source-/lemma-disjoint Swedish data.
