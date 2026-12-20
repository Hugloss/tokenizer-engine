# Cross-layer noisy-description recovery — preregistration

Status: protocol only; no implementation, fits or new measurements.
Base: 29e67a8e5a05f0bbc8752497099277d8148f1832.

## Motivation
EXP055 all-source agreement improved authored activity/parts combined accuracy
from 33/40 to 36/40 and abstention from 9/16 to 16/16, but answerable recall
fell from 24/24 to 20/24, including all four noisy answerable descriptions.
These are historical diagnostic results, not independent gold.

## Frozen comparison plan
A: ungated EXP055 baseline.
B: all-source agreement.
C: group spelling and derived sound hypotheses by original source span and
shared derivation; union alternatives, never count channels as independent votes.
D: C plus compound-head evidence, retaining unsplit alternatives.
E: D plus context-selected sense evidence, with explicit unknown state.
F: E plus scoped contradiction/negation handling.
G: F plus selective abstention calibrated on development only.

All variants must share the same candidate universe and source documents.
Preserve original bytes and offsets. Record source spans, derivation family,
candidate alternatives, omitted/truncated evidence and decision reasons.
No heuristic spelling or sound match alone establishes semantic identity.
Do not infer transitive synonym equivalence.

## Data and isolation
EXP055 is a regression cohort only, never tuning data. Report A-E16, A-E17,
P-E15 and P-E16 individually. Construct separate authored development and
holdout cohorts before implementation, grouped by lexical family and template
to prevent leakage. Include compounds, noncompounds, ambiguous heads,
historical/stylized spellings, exact homophones, scoped negation, identifiers,
unknown senses and conflicting context. Keep private source material out of
this public repository. Authored examples are not independently annotated
real-world Swedish gold; report those cohorts separately if later authorized.

## Evaluation
Report per cohort and variant: answerable accuracy, correct abstention,
coverage, selective risk (undefined at zero coverage), false expansion,
compound boundary exact match where annotated, and paired corrections and
regressions. Keep denominators and individual outcomes. No tuning on holdout.
Regression target: recover all four historical noisy answers without losing
any of the sixteen historical correct abstentions. This target alone cannot
justify promotion. Require held-out improvement over A and B on answerable
accuracy and abstention trade-off, with no silent source changes; otherwise
retain negative results and leave defaults unchanged.

## Verification
Freeze fixtures and implementation commit before execution. Use two CPU cores,
hash seeds 0 and 123, source hashes and row-level receipts. Test duplicate
channel invariance, alternative order invariance, truncation, contradictory
evidence, missing context, Unicode spans and unknown-sense abstention.
No heavy hosted CI. Record incomplete attempts explicitly.
Keep changes experiment-local; do not modify WORD010–012, EXP062 or
CHAREVID002 files. No production promotion in this protocol.

## Pilot revision 2

The compound, polarity and relationship paths share one span scanner.
Lookup keys use NFC after case folding for relationship and polarity cues.
The scanner preserves original codepoint offsets and combining marks.
Compare both Unicode representations and replay the existing authored pilot
against its frozen predictions. This revision leaves the separate EXP055
comparison and its holdout requirements unchanged.
