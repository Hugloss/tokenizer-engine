# EXP006 protocol — Interior-information identifiability (synthetic only)

**Pre-registered before any EXP006 fits.** Source owner: `tokenizer-engine`. This intentionally tests a *classification representation information gap*, not tokenizer superiority, Swedish linguistic competence, or causal language modeling.

## Problem identified by EXP005 review

EXP005 assigned class from first and last components while making all interior components neutral; therefore it could not expose a task on which retained interiors are necessary. EXP006 changes the target, not the EXP005 evidence. A success here establishes that a transparent interior-information signal can be used, **not** that the neural method outperforms established tokenizers.

## Frozen synthetic design

- 120 independently seeded **context IDs** (left and right opaque pseudostems); context group partitions: IDs 0–71 training (72), 72–95 validation (24), 96–119 test (24). No context ID, complete word, or unique interior pseudostem may cross splits.
- Three fictional target categories use three fixed visible Unicode spelling cues (`åra`, `öka`, `äta`); categories are deliberately identifiable for unseen pseudostems through their cues. These are **authored cues**, not dictionary semantics.
- Each context yields one 3-component and one 4-component form **for each** of the three target categories. Left/right are unchanged across a context's three category variants; for 4 components the second interior part is label-neutral and unchanged. Thus 6 rows per context; exact sizes train=432, validation=144, test=144, each class and length balanced.
- The label is determined **only** by the *first interior component* (position 2). The target component is a stable class cue plus a deterministic context-and-class-specific opaque suffix. Every held-out target full pseudostem is absent from training; the cue itself appears in training and testing (transferable rule). All forms are UTF-8 and are segmented using authored component boundaries (oracle).
- Both endpoints (and the neutral second interior) are class-independent within a context. Hence any deterministic endpoint-only representation must predict the same label for the three minimally different forms, limiting accuracy to exactly 1/3 on the balanced holdout, regardless of fit.

## Frozen arms (same slots and classifier for first three)

- `ends`: 4 slots of normalized 256-byte histograms, containing only the first component in slot 0 and last in slot 3.
- `all`: same 4 slots and same histogram transform, containing all component representations: left, target interior, optional neutral interior, right.
- `global`: the same 1024 feature shape, but full-form byte histogram only in slot 0.
- `char_tfidf`: independent char ngram TF-IDF (2–5) plus multinomial logistic-regression reference; feature-count not matched, no boundaries.
- All logistic heads use `LogisticRegression(max_iter=1000, C=10, random_state=0)` with three labels, fit once per arm, no hyperparameter search. No neural fits, tuning, or test-informed selection. Dataset and fitting are deterministic; no artificial reruns are represented as independent seeds.

## Frozen ablations / controls

- On the **frozen fitted all-component model**, evaluate held-out test rows with authored oracle boundaries, with the target boundary displaced *one Unicode codepoint* to the right, and with the entire 3-codepoint cue displaced across the left/target boundary. These are stress tests, not learned boundary inference; no retraining on corruption.
- Train an `all_shuffled` negative control on a deterministic, within-context permutation of target labels, preserving label balance and identical class-bearing text; evaluate it with the original held-out labels.
- Evaluate test accuracy, correct counts, multiclass log loss (natural units) and breakdown by 3/4 components. Include training and validation scores and exact denominators. Report chance=1/3 and uniform proper log loss=ln(3).
- Run with CPU affinity limited to exactly 2 cores and linear-algebra threads<=2; preserve Python, numpy, scikit-learn versions, affinity, source hashes and a complete portable JSON evidence receipt. Wall time not a comparative target.

## Confirmation and stopping

- Assert all minimal-pair invariants, no context/full-word/target-component leakage, and test-balance before fitting. Check UTF-8 accented boundaries and feature slot isolation.
- **Primary hypothesis:** `all` exceeds `ends` on held-out, context-disjoint words because only `all` retains information that determines the target. This is deliberately a *capacity/identifiability diagnostic* rather than an unbiased field evaluation.
- Negative controls: endpoint-only exactly 1/3; shuffle-trained model must not be presented as meaningful generalization. Corrupted boundaries may not degrade; retain either outcome.
- All test results and regressions must be reported; no production promotion without licensed real-Swedish evaluation and a later causal next-byte experiment.

## Source and fits

Commit this protocol prior to adding the model source and prior to fitting; freeze executable fixture, benchmark and tests at a source commit before local fits. Never alter frozen source after seeing holdout results; a follow-up requires a separate versioned experiment. Use no hosted GitHub Actions for training.
