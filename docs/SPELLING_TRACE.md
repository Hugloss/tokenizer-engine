# Spelling-variant audit + reversible trace (E1)

## Audit of existing `spelling_variants`

- Caller-supplied vocabulary and reviewed aliases only; no embedded
  language data. Heuristic Swedish keys (hv/fv/qv/w, dt, j-spellings,
  ä→e, interior-3 stylization) retrieve candidates, explicitly not
  identities or calibrated probabilities.
- Trust discipline already correct: only exact, unique
  NFC/casefold-normalized, or unambiguous reviewed-alias evidence
  populates `trusted_form`; heuristic-only and ambiguous lookups
  abstain with named reasons; original always returned.
- Evidence level: authored fixtures with preserved negatives. No
  admitted spelling-variant data yet (B7), so no correction accuracy
  or false-correction rate is claimed; that gate belongs to E2.

## What E1 adds

`src/tokenizer_engine/spelling_trace.py` adapts a lookup into the
representation contract: original surface is the safe output and is
never replaced, trusted/candidate forms are suggested/alternative
hypotheses scored `heuristic_strength` (never probability), and each
candidate carries a reversible `Transformation` whose `rule_id` names
the evidence edits (e.g. `initial_hv_to_v`). `SpellingTrace.round_trip()`
recovers the exact original. Fixtures: `tests/test_spelling_trace.py`.
