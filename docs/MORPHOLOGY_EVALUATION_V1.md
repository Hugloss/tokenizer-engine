# C7 and C8 evaluation controls, version 1

Use only authored checks until a source owner supplies separately authorized
held-out morphology evidence. Before a real run freeze lemma IDs, features,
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
