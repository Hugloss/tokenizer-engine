# SEM002 — Exact semantic-choice option swap and position-bias audit

## Preimplementation freeze — 2026-12-15

Source is public `Hugloss/tokenizer-engine` main commit `123134c75c480c09aba71f80f98b155987e71251`.
The original **unchanged** SEM001 authored 36-case dataset
`benchmarks/semantic_choices/cases.jsonl` is pinned to source SHA256
`51ef2b9ef5f9eb12e095cc2e037889168948bf1aac292c5f3727c024f6b9d689`.
Original labels: exactly 12 cases in each of the three phenomena
(compound interpretation, literal/figurative, sense paraphrase), each
with **5 gold A, 5 gold B, and 2 require-abstention** cases. The original
SEM001 scoring pipeline and original source bytes are not changed.

## Problem and hypothesis

Balancing A/B correct labels is **not sufficient** to detect a language
model that chooses a presentation position rather than a meaning.
A model answering `a` for all 36 originals and all 36 swapped versions
retains a superficially identical **15/36** aggregate accuracy on both
versions but changes its selected *meaning* for every case.

Pair each original public meaning-choice prompt with a **pure A/B swap**,
preserving exact text, focus, occurrence index, Unicode/byte source,
id and candidate strings. Both prompts have only original public
model-facing fields, NEVER `gold_choice`, `rationale`, `phenomenon`,
`group` or private learning bank data.

## Frozen protocol and correctness gates

- Create only `benchmarks/semantic_counterbalance/` plus a separate
  `tests/test_semantic_counterbalance.py` and consumer docs; avoid modifying
  SEM001's original scorer, bytes or WSD013's in-progress context cues.
- `load_public_cases()` must verify original SEM001 source SHA256 and
  existing SEM001 complete 36-row schema before using any input.
- `model_inputs(order='original'|'swapped')` returns the **same 36 exact
  original case IDs, text, focus and occurrence**, with only the two
  candidate interpretation strings exchanged for the swapped version.
  No gold or editorial hints may appear in prompt outputs.
- `load_predictions` accepts only full-coverage strict JSONL with
  `{'id': string, 'predicted_choice': 'a'|'b'|null}`, rejects missing,
  duplicated, unknown or invalid values. Require BOTH complete paired
  prediction files. Do not silently drop abstentions, missing calls or
  context-contradiction examples.
- Map swapped predictions back to original **semantic meaning identity**
  with `a↔b` and `null↔null`. Freeze full denominator (36), balanced
  per-phenomenon denominator (12), and grouped contrasts without changing
  SEM001 labels, score or original source.
- Primary diagnostic: **both-versions-correct / 36**, with
  per-phenomenon counts and exact all-gold abstention controls.
  Separately report semantic-choice consistency / 36, raw same-position
  selections, disagreement among both-selected cases, one-sided abstention,
  original and swapped accuracy, answerable coverage in both, correct
  abstention in both, and confidently wrong choices. Neither consistency
  nor selected-only precision may replace full paired accuracy.
- Must reject modified public source even when same 36 counts; original
  data and code SHA256s pinned. No arbitrary private cases, private uploads,
  HTTP model invocation, public storage of private predictions, inferred
  semantic labels or unauthorized source normalization.
- No model is included. This is a fixed **public, nonblind diagnostic**.
  Reporting even 36/36 on a copied-gold oracle is a **scorer control**,
  NOT an actual model measurement.

## Predeclared label-free controls

Exactly 36 paired cases, 30 answerable, 6 abstention-required.
1. Oracle copying fixed public gold and inverting swapped labels yields
   36/36 joint accuracy and 36/36 semantic consistency; test the scorer
   only, not a reported language-model result.
2. Always A for **both** variants: 15/36 original, 15/36 swapped; **0/36
   semantic consistency**, 0/36 both-correct, raw option-position agreement
   36/36, and 6/6 unsafe ambiguous guesses.
3. Always abstain for both: **36/36 consistent** but only 6/36 both-correct
   and 0/30 answerable coverage. Distinguishes confidence avoidance from
   understanding.
4. Always original A and swapped B: **36/36 semantically consistent**
   but only 15/36 both-correct; prevents gaming via agreement alone.
5. Equal aggregate accuracy can hide severe semantic inversion. No
   pseudo-model score is to be promoted from these controls.

## Predeclared outcome and negative result policy

Implement complete offline, standard-library scoring, CLI `inputs`,
`baselines` and `score` with source and prompt SHA256 identities,
additional tamper/Unicode/duplicate/denominator tests. Original
fixtures and source SHA pinned. No trained predictors, local inference or
external corpus are actually evaluated in this cycle: score from an
external already-frozen predictor is **NOT RUN** until two independently
produced full prediction files are supplied.

Tests must pass two hash seeds; current SEM001/WSD and source-neutral
stdlib regressions unchanged. Use minimal short GitHub exact-checkout
verification, remove temporary workflow before merge and preserve any
failed run. **No real Swedish generalization** or compound/synonym/
metaphor accuracy improvement claimed from arithmetic baselines.
