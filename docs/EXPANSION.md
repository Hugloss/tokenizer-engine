# Selective expansion policy (D3)

`src/tokenizer_engine/expansion.py` over the D1 schema: only
synonym/abbreviation edges expand, in asserted direction with matching
context and source sense. The original term always comes first.
When no target qualifies, `eligible_only_in_other_sense` means that
the context matched but the source sense was missing or different.
`eligible_only_in_other_context` means no eligible alternative matched
the context. Related, antonym and hierarchical edges remain ineligible.
Unconditional transitive expansion exists only as the named losing
baseline for fixtures/ablations. Precision/recall and the
false-expansion guard on admitted lexicon data (D2/B5) remain the
gate. Authored fixtures: `tests/test_expansion.py`.
