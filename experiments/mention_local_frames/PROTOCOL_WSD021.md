# WSD021 — Mention-local reviewed context frames for repeated Swedish words

**Predeclared before source code modification, benchmark execution or first
legacy predictions.** Starting merged main
`3e153f18dc7193bc49eeedbe27b9e1766e478842` (2026-12-15).
Independent [WSD020 source/exposure PR #102](https://github.com/Hugloss/tokenizer-engine/pull/102)
is not modified.

## Accuracy/safety hypothesis

The existing WSD008 `ContextFrameIndex.match()` uses
`_ordered()` and `_window()` to seek reviewed word anchors,
positive cues and blockers on either side of one exact source
`TextSpan`. The current `_links` only checks horizontal whitespace
and punctuation/line boundaries; neither ordered-anchor nor
cue-window matching stops when it passes **a second occurrence of
the identical focus form in the same source clause**. Unlike
WSD010 cues, WSD008's original cue windows can therefore (i) choose
the other occurrence's meaning, (ii) introduce a conflicting sense,
(iii) use a different occurrence's blocker to suppress an otherwise
supported meaning, and (iv) treat ordered anchors belonging to the
other occurrence as this occurrence's evidence. Example of
possible leakage:

    Eva bilade och Bo bilade ner till Lund.

A review frame requiring `after=("ner","till")` with
`max_gap=3` must **not** be attached to Eva's first
`bilade` if the intended pattern belongs to Bo's next
`bilade`.

This is a demonstrated *code-path hypothesis* to be evaluated on
source-frozen first-party authored counterfactuals, **not an
independent labeled language benchmark or observed population
error rate**. The first legacy run must capture all outcomes
even if the hypotheses fail.

## Original immutable fixtures and arms

Before modifying WSD008, commit:
- `frame_rules.json`: exactly four original reviewed rule groups
  `movement_window`, `key_before_window`,
  `ordered_direction`, `ordered_towel`, plus
  `towel_blocker` (five groups total), with explicit immutable
  frame IDs, sense IDs, same-declared-family provenance,
  focus surface, ordered before/after, skip and cue limits.
  This is caller-authored *reviewed source evidence*, not a
  downloaded Swedish lexicon or trained model.
- `cases.jsonl`: exactly **36** first-party authored, explicitly
  labeled `(focus,occurrence,rule_group,expected matched_senses)`
  diagnostic contrasts; includes positives, no-support/abstentions,
  two local contradictory senses, named focus casefold variants,
  ordered and cue windows, blocker isolation, punctuation, and
  newline controls. Source contains no private learning bank data
  or third-party publisher sentences.

Two source-identical arms:
A. **Legacy WSD008** unchanged from
`3e153f18dc7193bc49eeedbe27b9e1766e478842`, recording exact
per-case source SHA, focus UTF-8 bytes, original selected frame
IDs/senses and reasons under Python3.11 hash seeds 0/123.
B. **Minimal source-boundary fix**: with the same unchanged frame
inventory and full 36-case denominator, exclude any candidate
ordered-anchor, cue or blocker that requires crossing **another
word occurrence whose surface casefold equals the current focus**.
The bound is to the *original source mention*, never the case
label or expected sense. Keep original frame matching exact-case
as designed; even another capitalized spelling of the focus
acts as a cross-mention barrier. Do **not** split on arbitrary
different-focus words or block legitimate ordered-anchor
backtracking.

Retain exact punctuation/line-break semantics from already-merged
WSD019 shared `horizontal_word_gap`, immutable frame source
hashes, no normalization, no changes to compound segmentation,
WSD001 thresholds, reviewed synonyms/idioms, source text or
optional phrase rewrites.

## Frozen qualification gates, negative evidence

- New source-local arm must match **all 36** frozen reviewer
  source-evidence assertions; record any failure without retuning
  fixtures, rules, or per-row gold. Baseline may be correct or wrong;
  retain all 36 original outcomes and per-category comparisons.
- Preserve every **legacy-correct** frozen case (no regressions in
  the authored set) while removing alleged cross-occurrence
  false matches and false conflicts.
- Existing WSD008/WSD010/WSD013, WSD019 gap, WSD009 phrase,
  WSD011 direct-synonym/compound and WSD001 functionality
  must pass short focused standard-library unit suites.
- Exact source-index/UTF-8 byte positions and observed matched
  frame IDs remain visible; no hidden votes, source copying or
  whole-document semantic inference.
- Verify case/rule file SHA256, original baseline Git-source
  blob, full two-seed original/changed case-level receipts,
  exact source/decision IDs and scorecard with an **independent
  full-sample auditor** plus deliberate corruption tests.
  Original source and complete outcome SHA pins survive
  documentation, concurrent main integration and PR merge.
- No automatic new sense inference from unseen Swedish words,
  reviewed source license, independent test accuracy claim,
  translation, compound/paraphrase correctness, model training,
  default model promotion or speed/latency claim. Only the
  *source-bound interpretation safety invariant* is assessed.

## Implementation and merge policy

Prefer a small update to `contextual_frames.py` that
retains source-only `FrameEvidence` API, using exact
word spans and the already prepared `ContextDocument`.
For `_ordered`, check all intervening candidate words,
not merely the matching anchor token, so `max_gap` cannot
jump over another focus. For `_window`, stop before adding
a second focus on the same side. Do not prohibit multiple
different words, noun compounds or idiom words in legitimate
windows.

Use <= 2 short GitHub runner jobs for source-frozen verification
(0/123 seeds), no GPU/heavy PyTorch, no recurring hosted CI;
remove temporary workflow after evidence. Open a ready-for-review
PR, merge only when source/audit/test gates and clean main
integration actually pass. Preserve any test-harness failures
as negative provenance rather than deleting evidence.
