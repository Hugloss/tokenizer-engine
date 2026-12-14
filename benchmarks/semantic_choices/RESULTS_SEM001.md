# SEM001 — Frozen authored meaning-choice benchmark results

**Completion date:** 2026-12-14. This is a fixed first-party authored
semantic-choice *diagnostic*, not independent real-Swedish language-model
performance, not a trained predictor, and not a speed experiment.

## Source and preregistration

- Starting main: ee2e32b54e9e3ec54fe3a31e4f4cf6150b618838.
- Frozen protocol committed at d854c5c7f6b3bd8502f71a08c0b98713220b9c04.
- Frozen authored 36-case source committed **before scorer** at
  1fb5db887f11e63a955c075c996179497710c0d5.
- Original source JSONL SHA-256:
  51ef2b9ef5f9eb12e095cc2e037889168948bf1aac292c5f3727c024f6b9d689.
- Implementation source: benchmarks/semantic_choices/benchmark.py.
- First verification: [GitHub Actions 49399182481](https://github.com/Hugloss/tokenizer-engine/actions/runs/49399182481),
  head 4f80dfc22a822f545c701ae51faebc21bae97126,
  **SUCCESS** (28/28 tests).
- After source-hash pinning, independent clean-checkout verification:
  [GitHub Actions 49399536776](https://github.com/Hugloss/tokenizer-engine/actions/runs/49399536776),
  code-tested head 0a869b4eba843c27f10192bab5e44b1eb2182400,
  **SUCCESS** (29/29 tests), Python 3.11 Ubuntu.
- Focused invocation: python -m pip install . && python -m unittest
  tests.test_semantic_choices tests.test_context_challenge_benchmark
  tests.test_contextual_frames -v.
- Final focused tests: **29/29 PASS**; **11** new SEM001 tests, **9**
  earlier public contextual challenge tests, **9** WSD008 contextual-frame
  regression tests. Tests include source corruption, missing/duplicate IDs,
  Unicode codepoint/UTF-8 offsets, underspecified controls, exact metrics,
  and edits that preserve all counts but change the frozen source identity.
- CLI source validation and all three baseline scorecards executed successfully
  in the same original run; no source download, model fit or inference.

## Full 36-case authored cohort

| Phenomenon | Cases | Gold A | Gold B | Gold abstain |
| --- | ---: | ---: | ---: | ---: |
| Compound interpretation | 12 | 5 | 5 | 2 |
| Literal versus figurative | 12 | 5 | 5 | 2 |
| Synonym/sense paraphrase | 12 | 5 | 5 | 2 |
| **Complete** | **36** | **15** | **15** | **6** |

The frozen 36 cases contain 11 groups with distinct answers; a model must
get every member correct for a contrast group to count as fully correct.
Ambiguous examples remain in the denominator rather than disappearing.

## Original baseline outcomes

| Label-free static control | Correct / 36 | Exact accuracy | Clear coverage | Ambiguous correctly abstained | Confident errors |
| --- | ---: | ---: | ---: | ---: | ---: |
| Always A | 15 | 41.67% | 100% | 0/6 | 21 |
| Always B | 15 | 41.67% | 100% | 0/6 | 21 |
| Abstain all | 6 | 16.67% | 0% | 6/6 | 0 |

For each phenomenon, always-A and always-B score 5/12 (41.67%),
while abstain-all scores 2/12 (16.67%). These are reference
arithmetic/results of fixed label-free policies, not model improvement.

A copy-gold oracle inside the test suite correctly scores 36/36.
That is only an **arithmetic test of the scorer**. It is not a predictor,
not a semantic capability benchmark and not a reported language-model
accuracy result.

The published source SHA-256 is additionally **pinned in executable code**:
any altered case corpus is rejected even when all row counts and gold-label
balances are unchanged. The checksum-bearing scorecard emits *exact and macro accuracy*, accuracy on
the 30 answerable cases, selected precision, balanced A/B accuracy, clear
coverage, correct abstention on 6 underspecified examples, incorrect
confident selections and contrast-group consistency. Missing, forged and
duplicated prediction IDs are rejected; original text remains unmodified.

## Scientific decision

**Retain as a public evaluation harness, not a promoted model.**
It measures precisely the kinds of errors that token-speed and byte-accuracy
optimizations cannot see. No WSD008, WSD009, pretrained Swedish model or
learned tokenizer was evaluated against these 36 original gold labels, so
**no new semantic accuracy gain is claimed**. Do not select or tune a model
on the same visible public answers and then call the result heldout.

Real accuracy improvements require separately sourced, rights-cleared,
annotator-reviewed Swedish sentences, disjoint words/roots/expressions and
documents across development and untouched evaluation, stronger metaphor and
synonym gold and an actual externally selected model with calibrated
abstention. Historical SweWiC WSD006 538/999 and 542/999 test observations
measure a different *binary same-sense task* and remain unchanged.

The temporary one-shot Actions workflow is removed before merging and
does not impose a new recurring CI burden.
