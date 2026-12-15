# WSD015 — Guarded same-sense recall without retuning model weights

**Frozen before implementation, development sweep or real test execution.**
Base `main` `ed8c88179b95186cfa74e7bd6b097f3282c98e80`, 2026-12-15. Prior WSD014
already reported exploratory 569/999 (56.96%) clean Swedish same/different
WiC correctness, but only 109/500 same-sense true positives (21.8% recall).
**The original WSD014 test labels have been viewed.** New WSD015 results
must be classified as exploratory post-existing-test evidence, not a new
independent validation.

## Purpose

Optimize *true-positive same-sense recall* subject to fixed independently
measurable negative-class and aggregate-quality safeguards. An automated
same-meaning decision is dangerous when false positives authorize unsafe
synonyms or paraphrases. Improving recall by simply predicting "same"
on all pairs does not qualify.

Use **unchanged** trained/unsupervised WSD014 character 3/4/5-gram context IDF
based only on original SweWiC 2.0 train 4,486 pairs. No new features,
word forms, trained weights, source metadata or hyperparameter tuning.
Reference policy B0 = WSD014 fixed cutoff **0.05**.

## Predeclared rule (DEV only)

The 500 original publisher development cases (250 same, 250 different)
are the sole source of policy selection. Candidate thresholds are
`0.000, 0.005, 0.010, ..., 0.100` (21 values). A candidate is admissible
on DEV only if:
1. At least **200/250 negative** examples remain correctly identified
   (specificity >= 80%).
2. Its total development correct is at least **B0 DEV correct - 10**
   (no more than 2 percentage points absolute accuracy sacrifice).
3. Its same-sense true positives improve by at least **10/250**
   (at least four percentage points of recall).

If multiple admissible candidates, choose lexicographically:
**highest development TP**, then **highest overall correct**, then the
**highest cutoff** (less permissive tie break). If none meet all three,
fail closed: select B0 unchanged and record the full unsuccessful sweep.

Expose reusable task-neutral, immutable `recall_guard` threshold-score
snapshots with all 21 source-bound development confusion tables. Reject
non-DEV scope, malformed scores/labels, empty classes, duplicate or
unsorted threshold grids, nonfinite values, and mismatched counts.
No model download, no hidden cache or learned threshold from test.

## Original publisher source and result contract

Reuse WSD005 verified SweWiC 2.0 ZIP exact SHA-256
`5fe7ec9bf38f643a52a8074b705febaf28eb303efed4554105b2a9fab0d487c1`,
CC BY-SA 4.0 original train/dev/test license. Compare B0 and frozen
dev-selected policy on:
- Complete dev 500; full test 1,000;
- Primary exact-pair-clean test 999 (known dev:4/test:455 duplicate excluded);
- Router-compatible exact-clean test 997, with original evidence limitation.
Do not change any original source record, gold value, lexical surface,
metadata, corpus split, frame context, normalization or feature weights.

Replay WSD014 B0 DEV **285/500**, full test **570/1,000** and clean test
**569/999** or refuse to report a new outcome. Report paired exact
McNemar, confusion matrix, same-sense recall, different-sense specificity,
precision and total selected accuracy, even on regression.
Archive all 500 dev and 1,000 test case IDs, Boolean labels and full
B0/candidate predictions without raw publisher text, words or weights.

## Stop, interpretation and privacy

One source-pinned run. No threshold/feature/grid amendments after any
WSD015 test viewing. If policy selects too many false matches on test,
keep it as a negative risk finding and never promote to source-WSD default.
Run two CPU affinity only. No recurring hosted CI. Preserve original
failed verification attempts, immutable code-source/receipt SHA, complete
negative cases, and independent corruption checks.

**WSD015 does not measure actual compound understanding, metaphors,
synonym identity, safe expansion, pretrained LM semantic loss or
source/expression-disjoint real-world generalization.** A positive
result can only qualify a *binary usage task* and does not authorize
meaning rewrite. Real meaning-level sources and independent human-reviewed
annotations remain separate future gates.
