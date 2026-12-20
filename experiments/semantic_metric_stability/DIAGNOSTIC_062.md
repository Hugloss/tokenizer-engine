# EXP062 preliminary diagnostic

Source reference: 6ab846f98e03389158988adf4a1896455ec3a60c. Local manually reconstructed equivalent feature, classifier and fixture code (not a byte-verified checkout). scikit-learn 1.8.0, CPU affinity 0,1, numerical threads 2. One deterministic fit, C=1, fixed threshold .5. No hosted CI.

| Split | Correct | Identity | Variant | Brier |
|---|---:|---:|---:|---:|
| TRAIN | 11/12 | 6/6 | 5/6 | .095275435 |
| DEV | 8/8 | 4/4 | 4/4 | .061290599 |
| TEST | 9/12 | 6/6 | 3/6 | .117907022 |

TEST errors (stipulated labels): handel/reparation vs försäljning/lagning, positive, p=.46414643; reversed roles lagning/försäljning, negative, p=.50548449; växt/metall vs stål/planta, negative, p=.57802898. TRAIN music positive variant also fails, p=.43540620.

Character evidence does not establish semantic equivalence. Tiny authored fixture, no independent natural-language evidence, no frozen EXP059 comparison, no complete protocol execution or unit test run in this cycle. TEST now viewed; retain as regression diagnostic, not fresh selection evidence. No production promotion.
