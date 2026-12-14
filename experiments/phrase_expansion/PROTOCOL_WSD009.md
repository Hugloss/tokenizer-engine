# WSD009 — Prespecified whole-phrase expansion correctness protocol

Base: public `tokenizer-engine` main commit `3d813620c10a06d92f3c8e87422bb653d5f7a949`, after merged EXP049. The branch does not modify frozen EXP012/WSD001 semantic evidence, EXP040/047 Unicode receipts, the default constructor, or existing default expansion behavior. This protocol precedes qualification; exploratory code and fixtures existed when it was written, so it is **not** claimed as preregistration before implementation.

## Problem and hypothesis

A single-word renderer cannot replace an idiom or some metaphors without leaving grammatically misleading fragments. An optional full-phrase renderer should allow an already selected, reviewed sense and exact original word-level guards to produce the reviewed replacement **without rewriting neighboring words unintentionally**, while rejecting the same surface in insufficient or contradictory contexts. It must not pretend to infer the sense from the gold label.

## Frozen authored control families

1. Complete Swedish towel idiom: `kastade in handduken` -> `gav upp`, guarded by immediate right context `och avslutade`. Compare with the legacy one-word renderer's incomplete output.
2. Literal physical towel, even after deliberately supplying the *wrong* idiom sense: no phrase rewrite unless the right guard matches.
3. Two `handduken` mentions with different external senses in a single document: only the appropriate occurrence is rewritten; original and derived Unicode/byte offsets must match independent encodings.
4. Metaphorical `nyckeln till gåtan` versus literal `nyckeln till dörren` and punctuation-separated `nyckeln, till gåtan`.
5. Distinct `bilade` occurrences in one sentence, one demolition and one European car journey; show no transfer of one occurrence's local phrase to the other.
6. Left/right out-of-phrase guards, full-span consumption and conservative punctuation boundaries on `fick kalla fötter`.
7. Contradictory matching rewrites, repeated anchors and overlapping consumed phrases: fail closed.
8. Even when a sense is supplied by an outside provider, line/paragraph-separated phrase words or guard boundaries may never be consumed as one idiom (align with WSD008 context-frame safety). Include CR/LF, Unicode NEL/LINE/PARAGRAPH separators and an allowed nonbreaking-space contrast.
9. Stale source hashes and missing independent sense evidence: block expansion.
10. Immutable compiled template indexes and source fingerprint changes when guard declarations change.
11. Malformed declarations, invalid Unicode scalars, excessive guard length and control characters: reject.
12. Integrate with already merged WSD008 frames; single-family cues alone must not bypass the existing two-family WSD001 abstention policy.

## Verification and thresholds

- Test suite: `PYTHONPATH=src python -m unittest tests.test_phrase_expansion -v`; existing WSD/lexical/context tests must not regress. Run separately with `PYTHONHASHSEED=0` and `123` where available.
- **Primary gate:** all focused correctness controls pass under both seeds; no skipped tests or falsified end-to-end semantic claims. No performance threshold or statistical model fitting is part of this study.
- Source identity: record the exact tested head SHA and test runner after execution. Keep failures and corrective commits visible in PR history. Do not select only successful seeds.
- A scoped short GitHub runner is permissible to verify pure standard-library tests; never upload private samples or large model weights. A temporary runner must be removed before merge.
- No historical performance, token-count, segmentation or real Swedish WSD claims change because these tests are authored and oracle-conditioned.

## Planned negative controls

The old head-only rendering should not accidentally be described as a grammatical idiom rewrite; punctuation and misleading surface neighbors should defeat a template, and a wrongly selected sense alone should never authorize an unmatched full phrase. Conflicting replacements are abstentions, **not** losses hidden by dropping cases.
