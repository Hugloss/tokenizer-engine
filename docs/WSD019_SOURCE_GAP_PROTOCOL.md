# WSD019 — Horizontal source-gap contract (preimplementation protocol)

**Baseline:** public `tokenizer-engine` main commit `1331b0388c84556cd4da8952b5ca8bbf7a76258a`.
**Recorded:** December 15, 2026; no original publisher/customer data.

## Source-observed issue and fixed hypothesis

`contextual_frames._links` presently accepts any `str.isspace()`
separator other than CR/LF. In CPython, Unicode NEL (U+0085), line
separator (U+2028), paragraph separator (U+2029), vertical tab (U+000B)
and form feed (U+000C) are all whitespace; they therefore allow a
reviewed context cue to cross source lines/paragraphs unexpectedly.
`phrase_expansion._same_line_gap` already rejects these with a stricter
rule; `contextual_cues._same_line_gap` separately excludes a finite
list of vertical separators but admits certain ASCII record separators.

Predeclared change: one reusable, task-neutral `source_gaps.horizontal_word_gap`
predicate that permits only nonempty horizontal ASCII TAB or Unicode
space-separator category `Zs` between exact original word spans.
It must refuse CR, LF, NEL, U+2028, U+2029, VT, FF, ASCII record
separators U+001C–U+001F, punctuation, slash and empty gaps.
No source normalization, lexicon, model, scoring weights, trained
parameters or source byte offsets change.

Consumers to unify without changing their public signatures:
`contextual_frames._links`, `phrase_expansion._same_line_gap` and
`contextual_cues._same_line_gap`. The latter two keep their
compatibility helper names, delegating to the same shared predicate.

## Frozen tests and negative controls

- Direct 7+ helper tests: ASCII space, HTAB, NBSP, EM SPACE; vertical
  Unicode/ASCII separators, punctuation, empty source gaps, type guards.
- Native `ContextFrameIndex`: an after-anchor and nearby cue must
  **not** cross U+0085/U+2028/U+2029/VT/FF; preserve matching across
  horizontal whitespace and exact UTF-8/word-span identity.
- Existing phrase rewrite and contextual-cue regressions must remain
  byte-stable for horizontal-gap cases.
- A new authored context negative: `lager\u2028hjul` MUST NOT
  select bearing meaning from a cue on the other line. `lager hjul`
  is a *within-line* positive only when independent context evidence
  is otherwise sufficient; a single cue is never enough alone.
- Preserve the original cross-line false-match result as negative
  evidence. Run focused local tests and avoid hosted CI; do not
  present this source-boundary fix as real Swedish or SNI classifier
  accuracy improvement. Full exact checkout/native model tests and
  rights-cleared original datasets are separate gates.
