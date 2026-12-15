# WSD019 — Unified horizontal original-source gaps

**Preregistered:** [protocol](WSD019_SOURCE_GAP_PROTOCOL.md), based on
`1331b0388c84556cd4da8952b5ca8bbf7a76258a` (December 15, 2026).
**Scope:** task-neutral original-source cue, frame and phrase matching.
These are first-party authored source-boundary probes, NOT Swedish model
accuracy or protected SNI/spare-parts data.

## Reproduced baseline negative

A local Python 3.13 diagnostic enumerated all **29 Unicode characters**
for which `str.isspace()` is true. From the live previous implementation:

| Source-path predicate | Problematic whitespace admitted as word join |
| --- | --- |
| `contextual_frames._links` | **9**: VT U+000B, FF U+000C, ASCII FILE/GROUP/RECORD/UNIT separators U+001C–001F, Unicode NEL U+0085, LINE U+2028, PARAGRAPH U+2029 |
| `contextual_cues._same_line_gap` | **4**: U+001C–001F control/record separators |
| `phrase_expansion._same_line_gap` | No such vertical/control separators (reference horizontal-only rule) |

This is a counterexample to the old frame documentation that every
line break stops contextual matching. For instance `lager\u2028hjul`
could let a reviewed frame attach `hjul` across a paragraph boundary;
a caller might then score an ambiguous mechanical-bearing sense as if
the cue were on the same line. This is a **potential false-positive
feature path**, not a proven real-world classification mistake.

## Change and compatibility

`src/tokenizer_engine/source_gaps.py` now owns
`horizontal_word_gap(gap)`, allowing only nonempty ASCII HTAB or Unicode
category Zs whitespace. It does not normalize or replace source bytes.

All three consumers delegate to it:

- `contextual_frames._links`: the original after/before anchors and
  nearby context windows stop at any vertical separator, ASCII record
  control or punctuation;
- `contextual_cues._same_line_gap`: retains the previous method name
  and source-span selection, with a stricter rejection of U+001C–001F;
- `phrase_expansion._same_line_gap`: retains exactly its existing
  horizontal spacing acceptance using the shared implementation.

Ordinary ASCII spaces, HTAB, NBSP, EM SPACE and IDEOGRAPHIC SPACE stay
valid. No target label, compound/synonym sense ID, source offset,
ranking weight, calibration, model, privacy or rights policy changes.
The helper is standard-library-only and has no corpus dependency.

## Actual verification

- `PYTHONPATH=src python -m unittest discover -s tests -p test_source_gaps.py -v`
  completed **7/7 PASS** locally in Python 3.13, using the exact new
  module and test source files. Git content blobs match:
  source `0196b2267b2720be86938beb0d595a9c53810a63`, test
  `947a92680cd1137ce5c05789b1936d802c6698df`.
- The new integration suite `tests/test_source_gap_integration.py`
  was **syntax-checked** locally (exact blob
  `694b5b27632732260ee2d5135f942948b83644b0`) and committed.
  Its four native tests exercise full frame/cue/phrase behavior, but
  were **NOT executed** against an independently cloned complete
  tokenizer-engine checkout in this session: GitHub network access from
  the local execution container was unavailable.
- The 29-codepoint baseline diagnostic was executed from independent
  literal reproductions of the old source predicates; no complete
  native full-suite qualification or existing WSD benchmark replay
  was executed in this session. No host GitHub Actions were started.

This failure and the new restrictive source acceptance must be kept in
the research record even if future full native tests expose regressions.
Re-run existing WSD008, WSD009, WSD010/013 and WSD019 tests from a clean
commit and compare full historical experiment receipts before
production. The private classification-engine consumer must explicitly
update its pinned optional public package commit to receive this fix.
