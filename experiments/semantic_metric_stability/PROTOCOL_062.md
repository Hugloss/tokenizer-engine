# EXP062 — Semantic metric stability and unknown-cue generalization

Status: preregistration only; no results or production changes.

## Motivation
EXP061 (merge 29e67a8e5a05f0bbc8752497099277d8148f1832) reports 12 known-cue errors, all in the stipulated länk family under seed 17, even with oracle roles. The 216 unknown-cue abstentions are not solved meanings. The development-selected role threshold also failed. Treat these viewed examples as regression diagnostics, never fresh test evidence.

## Scope
Keep role extraction frozen and compare semantic metrics with supplied roles first, then automatic roles. Do not duplicate WORD010–012 activity-object, compound-head or polarity corpus work. Use independently authored fictional cue families; no private data. Freeze inputs, split identities, code and scoring before fitting.

## Arms
1. Exact reconstructed EXP059 signed metric.
2. Same features with deterministic regularized logistic regression.
3. Symmetric pair features (absolute difference and product), with signed role alignment.
4. Arm 3 plus TRAIN-only character/subword evidence for unknown cues.
5. Arm 4 plus learned context-conditioned fusion.
6. Arm 5 with auxiliary orthographic and phonetic similarity supervision; similarity is not equivalence.

Fit all applicable arms on identical TRAIN examples; choose regularization and thresholds on DEV only. Seeds 0,17,123; two CPU cores and two numerical threads. Report actual fits separately from evaluations. No hosted training CI.

## Splits and controls
Disjoint focus families and normalized pair identities across TRAIN/DEV/TEST, including reversed pairs. Cross known/unknown cue coverage with same/different/unsupported labels. Unknown does not automatically imply unsupported: separately label answerable OOV and truly unsupported cases. Hold out spelling transformations and wording templates as separate stress partitions. Record overlap checks and provenance. Pair reversal must preserve equivalence probability; swapping roles in only one mention is a separate contrast, not an invariance. Include homophones and related non-equivalent words. Do not use viewed länk examples for selection.

## Scoring
Primary: macro family accuracy on fresh answerable pairs, counting abstention as incorrect. Also report raw accuracy, safe decision accuracy, coverage, selective risk, unsupported false acceptance, known/OOV breakdown, per-seed worst case, Brier score and log loss on answerable pairs. Report family-cluster uncertainty, not independent observations across repeated seeds or templates. Freeze DEV calibration before TEST; compare no-threshold and calibrated policies. Preserve negative results and row-level probabilities. Report oracle versus automatic extraction separately.

## Acceptance
No production promotion on synthetic evidence. Require deterministic replay, source pins, audit reconstruction, split leakage tests, symmetry checks and all negative results in Research Atlas before claiming completed experiment. Independently sourced Swedish and downstream classification validation remain future gates.
