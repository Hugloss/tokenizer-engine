# CHARREF001 — Character n-gram reference exposes an abstention trade-off

**Predeclared protocol:** [PROTOCOL_CHARREF001.md](PROTOCOL_CHARREF001.md)
committed before implementation and measurement at `cb20a098696b5a3d0abbce7ed19b33733769f015`.
**Date:** December 15, 2026. **Status:** completed first-party-authored
retrospective diagnostic, **not** real Swedish SNI or supplier model accuracy.

## Frozen original source and method

This reuses the already-public WORD001 input bytes **without editing them**:
TRAIN SHA-256 `03cf3d1d0b69ef30989b92a1b83e29b05eab242a1e60977075608a67d2a8bc7f`
and VALIDATION SHA-256
`14ce87ac85e7a4d63dac86b9e28e08c6653558d67dc57e046518a1471b269e1a`.
The two domain populations each contain 8 authored TRAIN descriptions and
12 authored VALIDATION descriptions (10 answerable, 2 underspecified).

The new fixed reference uses all within-word character 3, 4 and 5-grams
with padded word boundaries and a binary feature set. TRAIN-only smoothed
IDF and L2-normalized cosine rank each class by maximum exemplar
similarity; a zero top score or exact 1e-12 top tie abstains. SNI-inspired
text is casefolded and spare-parts technical text is not. No pretrained
model, source dictionary, semantics, label code, validation-dependent
threshold, parameter search or actual original class data were used.

## Observed comparison (fixed 12-row denominator per domain)

| Authored domain | Previous TRAIN word IDF | New char 3–5-gram reference |
| --- | ---: | ---: |
| SNI-inspired overall exact | 10/12 (83.33%) | **10/12 (83.33%)** |
| SNI-inspired answerable Top-1 | 8/10 (80%) | **10/10 (100%)** |
| SNI-inspired underspecified abstained correctly | **2/2 (100%)** | **0/2 (0%)** |
| Spare-parts overall exact | 10/12 (83.33%) | **10/12 (83.33%)** |
| Spare-parts answerable Top-1 | 8/10 (80%) | **10/10 (100%)** |
| Spare-parts underspecified abstained correctly | **2/2 (100%)** | **0/2 (0%)** |

**Paired error shift:** the char reference recovers the authored
unseen-compound and synonym examples in both domains, but makes a
positive class prediction for every underspecified case. It does
**not** improve overall exact correctness: both score 10/12 in each
domain. Its apparent 100% clear-case accuracy is misleading unless
abstention failures remain in the denominator. This result is neither
"new compound understanding" nor a production-ready classifier.

The complete aggregate result is preserved in
[`RECEIPT_CHARREF001.json`](RECEIPT_CHARREF001.json), including
`failures_by_phenomenon: {"underspecified": 2}` per domain. The
original WORD001 baseline receipt remains unchanged. This authored,
model-design-visible validation is **not an independent holdout**.
No post-hoc score threshold was tuned on the observed cases.

## Verification actually executed

- Local Python **3.13**, standard library only, on a reconstructed
  exact-source subset; original two corpus files matched the public
  GitHub blob SHA-1 and protocol SHA-256 identities.
- `PYTHONHASHSEED=0, 1, 43 python -m unittest discover -s
  experiments/char_ngram_reference -q`: **11/11 PASS for each seed**
  (33 completed test executions). Tests cover fixed source identity,
  train-only fitting, permutation invariance, no word-boundary crossing,
  Swedish Unicode, protected SI-unit case distinctions, unseen-compound
  overlap, abstention negatives and complete aggregate receipt replay.
- Exact local Git content blobs match the connected GitHub files:
  `benchmark.py` = `699d5ca369dcac9fc782ba34b143c053535b4bd6`;
  `test_benchmark.py` = `7da2379b9f526f6301abb415c6e197af1863ce81`;
  `RECEIPT_CHARREF001.json` =
  `c28486d185e8b1e475f58e31b04955ebcdace94e`.
- One **initial test assertion failed** because it incorrectly
  expected the internal *ordered exemplar tuple* to be equal when
  TRAIN order was reversed. Model weights and predictions were
  unchanged. The test was corrected to compare invariant weights,
  exemplar membership and model scores. The failed test attempt is
  retained here; it was a test-harness assumption, not an observed
  model accuracy regression.
- Full independently cloned native tokenizer-engine and
  classification-engine/spare-parts test suites **not executed**.
  No publisher/source rights, real Swedish/classification generalization,
  calibrated confidence or prediction deployment were qualified.

## Consequence for next accuracy work

A char reference can rescue otherwise unrecognized compound substrings
but is liable to false confident matches on generic boilerplate. This
supports evaluating *selective evidence fusion and calibrated abstention*,
with original text, reviewed compound structure and context-bound
synonyms as separate evidence channels. However selecting thresholds
against this already-visible tiny validation would be overfitting.

Use an independent, rights-cleared TRAIN/VALIDATION with group-disjoint
SNI companies or supplier-disjoint part identities. Compare to the real
private char/hybrid SNI, technical+SI parts and sparse retrieval
baselines, retaining Top-1, macro, Top-k, abstention, source robustness
and any losses. Do not equate this minimal stdlib char reference with
the stronger sklearn models or a verified language understanding gain.
