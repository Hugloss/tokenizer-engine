# WSD008 — Conservative reviewed context frames (accuracy-first)

**Protocol frozen before implementation, on main 3d813620c10a06d92f3c8e87422bb653d5f7a949.**
This is a **first-party authored, source-neutral correctness study**, not a
trained Swedish language model, a publisher evaluation, or a claim of
improvement on SweWiC's locked 999-case clean test.

## Question
Can a reusable context-frame adapter express discriminative evidence for
ambiguous Swedish compounds, gapped idioms/metaphors, and selected
sense-specific synonym rewrites without increasing unsafe automatic expansions?

## Design and eligibility
- No private data, pretrained weights, corpus downloads, auto-paraphrases or
  dependencies in the package root. The source of all cues and semantic
  judgments must be declared by a consumer and included in a fingerprint.
- Frames anchor an **exact original word occurrence**. Ordered before/after
  anchors have bounded interposed words; punctuation and newlines stop matching.
- Optional bounded nearby words allow positive and negative contrast cues.
  Negated/contradictory guards veto a candidate rather than silently selecting.
- An optional compound lexeme constraint must match the analyzer's **safe,
  reversible, nonabstained** analysis. Do not equate morphological segmentation
  with established semantic meaning.
- Per-family matched rules collapse to the strongest declared signal; if
  different senses match, retain hits but emit **zero** selection signals.
- Existing WSD001 route_evidence defaults to at least two source families.
  Frame evidence by itself must not quietly bypass this safeguard.
- The WSD003 direct-only, POS-checked, reviewed form/template contract remains
  authoritative for any optional synonym rewrite; no graph transitive closure.
- Strict source/offset integrity: no normalization of original text, exact
  Unicode/codepoint and UTF-8 preservation, no hidden global caches.
- Reproducible, source-order-independent frame-index digest and read-only index.

## Predeclared test oracles
Authored examples include identical **bilade** occurrences with drive/demolish
contexts, gapped **kastade han in handduken** versus a physical towel, negated
and punctuation-separated idioms, a **skog+s+väg** linker versus a known-whole
collision, **mus** as a computer device versus an animal, and conflicting
frame abstention. Include duplicate-rule correlation, repeated-anchor
backtracking, malformed Unicode, forged text spans and read-only evidence.

Pass criterion: all new focused behavioral tests pass; no explicitly authored
negative contrast receives an unsafe selection; conflicting frames produce no
signals; WSD001's default two-family selection remains intact. Failures are
documented and must not be hidden by dropping cases. No post-test tuning can
turn these authored controls into held-out accuracy evidence.

## External evidence / future Level 3 work
The already-published two real SweWiC WSD006 baselines are only 538/999
(53.85%) and 542/999 (54.25%) on the clean test; their direct WSD007
head-to-head difference is four cases (paired p≈0.875). Do **not** retune or
report a new improvement on that same observed test. Novel corpus-sourced
sense-ID, compound and metaphor claims require new independently reviewed
labels, rights checks, train/dev/test isolation, and a locked future test.

Research candidates: SALDO / Swesaurus lexical senses, SweFN 2.0 semantic
frames, WordNet–SALDO links; all require their own provenance, licensing and
schema review. Repository API includes no copies of publisher rows.

## Verification to record
Exact branch head, focused Python unittest invocation/outcome, source-integrity
and safety failures, and status of any PR. Avoid recurring heavy GitHub CI.
