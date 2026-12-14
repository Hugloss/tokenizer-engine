# SEM001 — Frozen accuracy-first three-phenomenon meaning-choice benchmark

**Frozen before benchmark implementation.** Base main at merge commit
`ee2e32b54e9e3ec54fe3a31e4f4cf6150b618838`. In-progress parallel
PRs #75 (compound root disjointness), #76 (anchored cue predictions) and
#77 (whole-phrase rendering) are out of scope and must not be modified.

## Motivation and measurement

The tokenizer's byte-exact and context-encoding tests do not establish meaning
accuracy. The real SweWiC WSD006 999-case clean same/different results
(538/999 and 542/999) do not cover explicit metaphor/literal contrasts,
compound **interpretation**, or context-sensitive synonym meaning. This
benchmark isolates these three *related but distinct* tasks.

## Public source (first-party editorial)

Freeze **36 authored Swedish meaning-choice cases** in a standalone JSONL
file before writing scorer/model code, exactly 12 each for:
- `compound_interpretation`: pick the appropriate compound meaning, including
  lexicalized forms such as `rödhake` and reversible-but-noncompositional
  cases like `hårddisk`.
- `literal_figurative`: idioms and metaphors contrasted with literal usage.
- `sense_paraphrase`: same original word in clearly different contexts;
  select the appropriate paraphrase, without claiming substitutions are
  grammar-preserving universal synonyms.

Each case declares text, exact whole-word focus and occurrence ordinal,
competing candidate meanings A/B, expected `a` or `b` or `null`
(abstain), first-party rationale and a contrast group. Exactly **5 A,
5 B, 2 abstentions per phenomenon**. These are editorial judgments, not
independently reviewed linguistic gold. Distinct from SweWiC publisher
sentences, private bank questions, labels and model weights.

## Measurement protocol

Scorer must:
- fully validate records and original UTF-8/word spans before metric computation;
- reject wrong schema, unknown labels, duplicate IDs, missing/extra IDs,
  malformed Unicode and invalid focus ordinals;
- accept externally supplied predictions only, with no case text/gold exposed
  through a predictions API;
- report a fixed, complete denominator and macro accuracy across all three
  phenomena, each group's exact accuracy, clear-case coverage and selective
  precision, abstention-control accuracy, unsafe confident error count,
  and contrast-pair completeness without cherry-picking;
- report static, *label-free* always-A and abstain-all controls. The label
  balance must not be used by a model to tune predictions on this file.
- attach deterministic source SHA-256 to results.
- never claim authored fixtures measure unbiased out-of-distribution
  generalization or improve independently held-out Swedish accuracy.

## Acceptance and negative evidence

Published 36-case fixture must load; all fixed probes and corruption tests
pass; source/prediction overlap must be complete; no external data, heavy
model or recurring Actions workflow. No candidate semantic predictor is
shipped with this benchmark. A model must use a separate training/development
source and freeze before submission; fitting on these examples would make
the result an in-sample diagnostic only. If cases or score definitions change,
version benchmark rather than silently replacing frozen evidence.

Private corpora stay private and cannot be output through public CI or
public prediction receipts. These are public authored educational probes.
