# E2 — Misspelling correction with false-correction guard

**Frozen 2026-12-27, before measurement.** Builds on EXP051's
spelling-variant evidence. Authored fixtures only; not real
Swedish gold.

## Guard (pre-registered)

`tokenizer_engine.correction.correct_word` rewrites a word only
when the `SpellingVariantIndex` returns a *trusted* form that
differs from the input — i.e. unique normalized-exact or unique
reviewed-alias evidence. Heuristic-only candidates, ambiguous
normalized forms, and exact matches always abstain/preserve.
`correct_text` never modifies identifier spans.

## Cohorts (frozen in `fixture.py`, EXP051 vocabulary)

- **Correctable misspellings**: case/NFC variants of vocabulary
  words and unique reviewed aliases. Correction accuracy =
  fraction corrected to the expected trusted form.
- **Correct text**: exact vocabulary words, including
  homophone/near-homophone collisions (hjul/jul, verk/värk).
  False-correction rate = fraction changed at all.
- **Identifiers**: part codes, short codes, dimensions, email
  and URL spans in text. Identifier preservation = fraction
  byte-identical.

## Done when

Receipt with all three rates on the frozen fixtures; the
false-correction guard (trusted-only) is the pre-registered
policy, not tuned after seeing outcomes. Unsafe first-candidate
correction is reported as a negative control only.
