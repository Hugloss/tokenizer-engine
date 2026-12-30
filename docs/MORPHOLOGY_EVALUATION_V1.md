# C7 and C8 evaluation controls, version 1

Use only authored checks for qualification until a source owner supplies
separately authorized held-out morphology evidence. The explicitly approved
source-development diagnostic below does not qualify a holdout. Before a real run freeze lemma IDs, features,
formation labels, distinct-lexeme pairs, split exclusions, lexicon snapshot,
producer revision and the compound configuration. Keep a separate development
set. Do not select rules on the test cases. The controls below are deterministic
and require no fitting or seeds.

- Score inflections and derivations separately. A unique relation of the
  correct kind and target lemma counts toward base accuracy. Exact accuracy
  also requires the declared feature set. Keep abstentions and ambiguous
  predictions in both denominators. Never resolve a candidate using gold.
- Measure false merges on separately reviewed pairs of forms belonging to
  different lexemes. Count one error if both resolve to the same lemma and
  part of speech. Only exact lemma and inflection relations identify a
  lexeme. Do not collapse derivations into their bases. Report resolved-pair
  coverage and the conditional error rate as well as errors per input pair.
  A zero denominator is unavailable.
- Independently run the frozen compound analyzer on every derivation.
  A recognized or partial top result with more than one piece counts as
  a split. Record partial splits separately. Require exact round trips.
  Report paired counts against a fixed baseline on the very same surfaces.
  Neither a morphological relation nor a correct base implies a safe split.
- Keep results disaggregated by arm. Preserve failed, ambiguous and negative
  results. Report support and uncertainty before drawing a real-data conclusion.
  A historical unknown-span score does not qualify a new morphology analyzer.

## Authored receipt and split guard

Use `experiments.morphology_receipt.authored_receipt` with ordered cases
and distinct pairs. Supply JSON-compatible constructor arguments for
`analyzer` (lexicon and optional paradigms), `baseline` and `candidate`
(frequencies and flags), plus the code commit and UTC timestamp. Preserve
these inputs privately for replay. The shared receipt hashes the cohort,
each constructor configuration and this protocol. The commit and compute
budget are caller declarations. The receipt cannot qualify held-out data.

Choose `max_split_increase` before evaluation, as a fraction from zero to
one. Compare (introduced minus removed splits) divided by all derivations
against that inclusive limit. Exceeding it records a negative result. With
no derivations the guard is unavailable and the result is inconclusive.
A pass applies only to the overall split rate. Inspect partial rates,
morphology coverage, exact accuracy and false merges separately. Run
`uv run --locked --extra research python -m unittest experiments.test_morphology_eval`
for a reproducible authored regression and an unchanged baseline control.

## Authorized source-development diagnostic (not qualification)

The source owner may explicitly approve exact original bytes for a local,
noncommercial, aggregate-only **development** diagnostic before a complete
independent holdout inventory exists. This exception is not gold admission.
Use only receipt-bound source proposals from the development arm of the
fixed family partition; exclude known prior exposure and do not score
reserved families. Document incomplete exposure and missing independently
reviewed distinct-lexeme controls; their error rate is unavailable, not zero.

The separate approved SAOL citation lexicon consumes only citation form
and POS fields, excluding ambiguous aliases and unsupported/conflicting POS.
No paradigm, source answer, frequency value, or semantic relation is read
into the lexicon. Repeated same-form/POS entries are not proof of distinct
lexemes. The exact-lemma short-circuit stays unchanged.

Freeze seed 20261230, 20% reserved family partition, uniform compound
relative evidence weight 10 (not measured frequencies), default compound
settings and no explicit paradigms. Compare the unchanged baseline to an
experimental unique-derivation abstention veto (no production change).
The veto returns reversible unsplit unknown only when the baseline splits
and the morphology analyzer gives one unambiguous derivation; it cannot
introduce a split by construction. A reduction does not prove that the
suppressed splits were wrong or that genuine compounds are preserved.
Report all outcomes and base/surface lexicon coverage, and do not promote
from this development evidence. No per-word output leaves private storage.
