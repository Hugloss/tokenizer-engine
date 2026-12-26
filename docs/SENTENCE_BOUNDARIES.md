# Sentence boundaries (F3)

Implementation: `src/tokenizer_engine/sentences.py`; authored fixtures
in `tests/test_sentences.py`. Heuristic producer for the contract's
registered `sentence` kind — no boundary-accuracy claim on real
Swedish text.

## Behaviour

- `find_sentences(text)` returns trimmed spans with exact codepoint
  offsets; surfaces plus the whitespace gaps between them reproduce
  the input. `sentence_annotations(source)` emits contract
  annotations whose byte offsets slice the same surface in UTF-8.
- **No split by default.** A short record without terminal
  punctuation is one sentence. A period splits only before an
  uppercase/digit continuation (optionally behind an opening quote
  or bracket) or at end of text.
- A period never splits after a known Swedish abbreviation
  (`t.ex.`, `bl.a.`, `m.m.`, `ca.`, `kl.`, …), after a single-letter
  initial (`A. B. Svensson`), between digits (decimals, times,
  section numbers), or inside a token (URLs, `M12x1.5`).
- Terminator runs (`...`, `?!`) and closing quotes/brackets stay
  with their sentence; ellipsis before lowercase is intra-sentence.
- A blank line is a boundary even without terminal punctuation.
  LF and CRLF both work, including whitespace-only lines. A single
  newline alone does not end a sentence. `SentenceSpan.content_end`
  gives the codepoint offset before the terminator and any closing
  punctuation that follows it. Negation scopes use this offset.

## Limits and gate

- A known abbreviation is never sentence-final here, so
  `... verktyg m.m. Nästa mening.` remains one span. That ambiguity
  is real Swedish usage and is not resolvable by a longer list.
- Evidence is authored fixtures only (including offset and
  UTF-8 byte-slicing properties). The plan's F3 gate — boundary
  accuracy on admitted gold — remains open; until then this is a
  conservative producer, not a measured segmenter.
