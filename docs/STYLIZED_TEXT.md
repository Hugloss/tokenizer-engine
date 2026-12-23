# Stylized-text flagging (E8)

`src/tokenizer_engine/stylized.py` flags digit/symbol-substituted
tokens (`W3xthuset`, `h4llå`, `sk0gen`) with a candidate reading as
provenance-carrying evidence. Original surface always preserved;
nothing is normalized or rewritten. Authored fixtures only
(`tests/test_stylized.py`); no detection accuracy claim without
admitted stylized text.

## Overlap with E6 identifiers (found during E8)

The identifier recognizer also claims mostly-letter stylized tokens
(`W3xthuset` as part_number, `h4llå` as alphanumeric_code). Resolution
in this slice: identifiers win only when identifier-shaped (separator
or digit-majority: `6205-2RS`, `M12x1.5`, `24V`, `AB123`); mostly-letter
single-substitution tokens are flagged stylized. Consumers may still
see both annotations from the two modules and decide; neither module
rewrites the surface, so the overlap is safe but should be revisited
if a consumer needs a single partition.

Contract kind `stylized` is unregistered in 0.1.0, preserved and
flagged per D4, pending a minor registry addition alongside the
morphology kinds.
