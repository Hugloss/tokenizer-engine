# Selective expansion policy (D3)

`src/tokenizer_engine/expansion.py` over the D1 schema: only
synonym/abbreviation edges expand, in asserted direction with matching
context and source sense; related/antonym/hierarchy never do. Abstention with named
reason when eligible evidence is scoped to another context or only
ineligible relations exist; original term always retained first.
Unconditional transitive expansion exists only as the named losing
baseline for fixtures/ablations. Precision/recall and the
false-expansion guard on admitted lexicon data (D2/B5) remain the
gate. Authored fixtures: `tests/test_expansion.py`.
