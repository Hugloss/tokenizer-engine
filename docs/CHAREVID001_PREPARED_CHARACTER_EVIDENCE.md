# CHAREVID001 — Prepared task-neutral character evidence (preregistered)

Date: 2026-12-15. **Public source base:** `0afc2f82e317fcb4954155088097efb2ce4fefa3`.
This plan is committed before new code or tests. It builds on
[CHARREF001](../char_ngram_reference/PROTOCOL_CHARREF001.md) and
[CHARREF002](../char_ngram_specificity/PROTOCOL_CHARREF002.md), which are
already authored, visible *diagnostics*, not independent classifier results.

## Goal and ownership

Extract a small standard-library-only **label-free** reusable feature
compiler for within-word character n-grams, TRAIN-only smoothed document
frequency and cosine evidence. The public package must not learn or
know SNI codes, spare-parts families, source/supplier identities,
training permissions, classifier class priors, tie policies or
automatic acceptance rules.

Existing CHARREF001/002 historical code and receipts stay byte-for-byte
unchanged. This is a new API, **not** a refit or accuracy claim.
The private `classification-engine` owns any downstream per-label
classification, group weighting and approval.

## Fixed compatibility contract

- Document features are binary sets of Unicode word-internal 3-,4-,5-grams
  after padding each original `\w+` surface by one ASCII space.
  Casefold opt-in. Do not normalize/alter the original UTF-8 bytes.
- Compile each TRAIN string **once**, gathering document-frequency
  statistics and immutable word-derived gram sets. No TEST/VALIDATION
  access on fit, no raw source string in fitted profile.
- Fixed squared idf weight `(1 + log((N+1)/(df+1)))**2`,
  unseen query gram uses the `df=0` weight for its norm;
  cosine numerator includes only known shared TRAIN grams.
- `CompiledCharEvidence` has prepared queries bound to the exact
  originating profile instance and returns source-exemplar cosine
  vectors. It also exposes a bounded opt-in shared gram intersection
  (sensitive if source text is private).
- Exact scores on unchanged CHARREF001 original 8/12 SNI and 8/12
  spare-parts cohorts must match the frozen reference calculation for
  each exemplar. No class-max ranking/tie gate in this module.
- Keep instance/profile repr private and fail closed on cross-profile
  prepared queries, malformed input, nonfinite/bad bounds and size
  overflows. Do not serialize/copy learned vocabulary by default.
- All optional neural/PyTorch functionality remains separately gated.

## Predeclared test plan / evidence boundaries

Test exact frozen source and score parity, UTF-8/case policy including
`10mF` vs `10MF`, empty query, unknown gram norms, single TRAIN
pass, reusable query preparation, cross-profile mismatch, corpus/input
budgets, deterministic exact results across 3 Python hash seeds,
no private text in ordinary repr, and source row scan never repeated.

Rerun unchanged CHARREF001 and CHARREF002 diagnostic suites in a local
subset with exact GitHub blob IDs. No hosted Actions. Preserve
any numeric deviations and unsuccessful tests. This API makes no
independent SNI/parts accuracy, runtime acceleration, private data
rights or production model claims. A separately reviewed private
consumer may reuse this prepared evidence later.
