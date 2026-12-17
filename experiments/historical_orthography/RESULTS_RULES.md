# Authored historical rule diagnostic

Locally reproduced the candidate-generation and scoring logic on 7 unseen source forms and 8 negative controls. This was a standalone reproduction, not execution of the committed test suite.

| Method | Target recall | Negative inputs with changed candidates |
|---|---:|---:|
| Exact | 0/7 | 0/8 |
| Memorized | 0/7 | 0/8 |
| Rules | 7/7 | 6/8 |
| Lexicon-gated rules | 7/7 | 0/8 |

The lexicon was authored with knowledge of the evaluation targets and controls; its result is an oracle-like diagnostic, not independent generalization evidence. Rules are hand-specified, not learned. No semantic accuracy, timing or production claim. Next: freeze an independently sourced lexicon, add ambiguous valid-word collisions and held-out rule families, run the committed suite, and report precision and abstention separately.
