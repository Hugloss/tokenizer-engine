# Default UTF-8 source-coordinate construction — production qualification

`ContextDocument.from_text` now uses **one already-validated Unicode
codepoint scan** to construct exact UTF-8 byte offsets. It maintains a
local `byte_pos` and adds **1/2/3/4** for a scalar respectively below
U+0080/U+0800/U+10000/else, instead of repeatedly encoding every
character as UTF-8 and reading the previous list item.

## Why this exact implementation is safe

The constructor still calls the same strict `_utf8(text)` first:
invalid Unicode surrogates raise `ValueError`, non-string arguments
raise `TypeError`, and the original source bytes are hashed exactly
as before. The same `word_spans(text)` receives unmodified original
text, and the same original start-word, casefolded surface/mention
indexes and immutable mappings are constructed. No normalization,
grapheme segmentation, cache or repeated lexical-source traversal
was introduced. The classmethod still instantiates `cls`, so
subclasses retain their existing construction behavior.

The new independent production test
[`test_context_document_original_encoding.py`](../tests/test_context_document_original_encoding.py)
reimplements the **old** per-character
`len(char.encode('utf-8'))` coordinate calculation in test code,
independently of the experimental ordinal-width candidate. It
compares complete public fields, offsets and Unicode boundaries,
includes 128 reproducible varied Unicode strings, exact invalid
scalar/error parity and subclass/read-only-index regressions.

## Prior evidence (do not mix experiments)

- [EXP040](../experiments/ordinal_utf8_offsets/RESULTS_040.md)
  measured the experimental complete original-vs-ordinal constructor
  on four authored 13,860–27,040-codepoint source classes:
  original/candidate **1.0753×–1.1640×**, **8/8** original two-core
  hash-seed×class cells above strict 1.05× and 144 complete original
  timing samples.
- [EXP047](../experiments/source_offset_crossover/RESULTS_047.md)
  compared eight newly authored source classes spanning empty to
  14,960 codepoints; all **16/16** frozen stratified gates passed,
  288 complete original timing samples. Empty/single-word ratios
  near 1.00× are **neutral within noise**; do not claim significant
  improvements there.
- The [EXP038 multibyte performance gate failure](../experiments/utf8_offset_reuse/RESULTS_038.md)
  is preserved; its **different** UTF-8 lead-byte strategy must
  not be retroactively classified as a success.

These are two CPU-pinned CPython 3.11.18 synthetic constructor
component benchmarks, **not** a new before/after measurement of this
production commit. Original source and raw receipts remain immutable.
Other Python runtimes, actual cold-new-source throughput, process
memory, real Swedish sense correctness, compound tokenization
accuracy, learned codec token savings, and generative-model latency
have **not** been established. The focused production test suite
qualifies exact output/error compatibility, not the latter benefits.
