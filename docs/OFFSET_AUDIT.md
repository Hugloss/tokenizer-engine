# Offset audit (A8)

Which offset unit each emitter uses, audited 2026-12-22. Property
tests in `tests/test_offset_audit.py`: slicing by codepoint offsets
yields the surface, and slicing the UTF-8 encoding by byte offsets
yields the same surface encoded, across åäö, combining marks,
regional-indicator flags and ZWJ sequences.

| Emitter | start/end | byte offsets | Notes |
| --- | --- | --- | --- |
| `contract.Span` / `SourceText.byte_offset` | codepoint | UTF-8, derived | Surface derived from source, never stored |
| `compounds.CompoundPiece` | codepoint in word | UTF-8 in word | `verify_round_trip` checks both |
| `CompoundTokenizer.decide_contract` annotations | codepoint | UTF-8 | Piece offsets checked against source |
| `identifiers.IdentifierSpan` | codepoint | via contract adapter | `identifier_annotations` adds byte offsets |
| `sense_fusion.word_spans` / `TextSpan` | codepoint | none | Surface stored; slice-checked by consumers |
| `compact_context` mentions | codepoint | UTF-8 via document index | Both carried explicitly |

## Findings

- No codepoint/byte conflation found in the audited emitters.
- **Grapheme clusters are not an offset unit anywhere.** `word_spans`
  uses Unicode `\w+`, which excludes combining marks: `e` + U+0301 is
  one grapheme. The mark is omitted, so a word containing it can
  split into two spans. Regional indicators and ZWJ
  sequences fall outside word spans entirely. Consumers needing
  grapheme boundaries must segment separately and map onto codepoint
  offsets; span boundaries must not be assumed grapheme-aligned.
- Byte offsets are always UTF-8 byte positions in the exact source
  text, never in a normalized form. No emitter normalizes before
  measuring; NFC/NFD variants of the same word have different offsets
  and both are preserved as-is.
