# Multi-word expressions (F1)

`src/tokenizer_engine/mwe.py`: caller-lexicon phrase matching,
case-insensitive on word boundaries, exact offsets, registered
contract kind `mwe`. Matches are a layer: overlaps are all reported;
`longest_non_overlapping` is an explicit consumer selection, never
silently applied. No bundled phrase list and no discovery; precision/
recall needs admitted gold (B10). Authored fixtures:
`tests/test_mwe.py`.
