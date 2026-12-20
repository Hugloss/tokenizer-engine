# EXP062 — Preliminary lexical fusion ablation

Source reference e86f171df4f137c8d6b3c5548481acd3bf84180e. Manually reconstructed equivalent character and lexical features, fixture and logistic pipeline, not byte-verified source execution. CPU affinity 0,1; numerical threads 2; sklearn 1.8.0. C=1, fixed .5 threshold. Three fits per pass, two passes, byte-identical textual outputs. Existing viewed 32-row fixture, not fresh test evidence. Lexical groups derived only from TRAIN stipulated positive and negative cue variant pairs.

| Arm | TRAIN correct / variant | DEV correct / variant | TEST correct / variant | TRAIN Brier | DEV Brier | TEST Brier |
|---|---|---|---|---:|---:|---:|
| Character | 11/12; 5/6 | 8/8; 4/4 | 9/12; 3/6 | .095275435 | .061290599 | .117907022 |
| Lexical | 12/12; 6/6 | 4/8; 2/4 | 6/12; 3/6 | .005086390 | .290693720 | .290693720 |
| Combined | 12/12; 6/6 | 7/8; 3/4 | 9/12; 3/6 | .004911525 | .112073150 | .145547052 |

Nonzero lexical feature values: TRAIN 54, DEV 0, TEST 0. Combined improves training but not test accuracy and worsens Brier. Lexical-only cannot distinguish any held-out rows. Character arm reproduces earlier diagnostic aggregates. This is a coverage-shift diagnostic, not proof against independently sourced lexical resources. Next: explicit missing-view fallback and train-only simulated view dropout, frozen independent resources and fresh families. No threshold tuning on viewed TEST. No hosted CI, production changes, full protocol completion or repository unit-test verification.
