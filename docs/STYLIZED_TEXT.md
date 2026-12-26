# Stylized-text flagging (E8)

`src/tokenizer_engine/stylized.py` flags digit/symbol-substituted
tokens (`W3xthuset`, `h4llå`, `sk0gen`) with a candidate reading as
provenance-carrying evidence. Original surface always preserved;
nothing is normalized or rewritten. Authored fixtures only
(`tests/test_stylized.py`); no detection accuracy claim without
admitted stylized text.

Punctuation separates evidence even when there is no intervening space.
For example, `h4llå,24V` suggests `hallå` for the first word only.
Email addresses are consumed together so their `@` cannot become a
proposed letter. Separators and punctuation remain in the source.

## Overlap with E6 identifiers (found during E8)

The identifier recognizer also claims mostly-letter stylized tokens
(`W3xthuset` as part_number, `h4llå` as alphanumeric_code). Resolution
in this slice gives priority to recognized dimensions, identifiers with
internal separators, and identifiers with at least as many digits as
letters. Mostly-letter single-substitution tokens can still be flagged.
Consumers may still
see both annotations from the two modules and decide; neither module
rewrites the surface, so the overlap is safe but should be revisited
if a consumer needs a single partition.

Contract kind `stylized` is unregistered in 0.1.0, preserved and
flagged per D4, pending a minor registry addition alongside the
morphology kinds.
