# Exact-source six-arm diagnostic
Pinned Python source commit 227a69733d556112a8bedaa73e49a9c9255e6afe. Twelve local Python files matched Git blob hashes (eight retained files plus classifier, benchmark, compare_models, test_compare_models). NumPy 2.3.5, sklearn 1.8.0. CPU affinity 0,1; numerical threads 2. Under PYTHONHASHSEED 0 and 123, compare_models.py completed two comparisons per process (32 fits total); output SHA256 both 23b85088e52b87be30436a2003d5c636ef015fdcef4d2bbb489aa37d59362edb. Independent test_compare_models passed in both processes (16 additional fits, 384 audited rows). test_dropout_fusion and test_fusion passed 9/9 twice. No hosted CI.

| Arm | TRAIN | DEV | TEST | TEST Brier | TEST variant |
|---|---:|---:|---:|---:|---:|
| Character | 11/12 | 8/8 | 9/12 | .11790702247689933 | 3/6 |
| Lexical | 12/12 | 4/8 | 6/12 | .2906937204429165 | 3/6 |
| Combined | 12/12 | 7/8 | 9/12 | .14554705240263713 | 3/6 |
| Hard | 12/12 | 8/8 | 9/12 | .11790702247689933 | 3/6 |
| Soft | 12/12 | 8/8 | 9/12 | .11790702247689933 | 3/6 |
| Dropout | 12/12 | 8/8 | 8/12 | .11920707328011211 | 2/6 |

Dropout retains all three character errors and adds positive växt/metall vs planta/stål (p=.49582415673771246). Hard/soft exact fallback checks pass. No fresh evidence: viewed 32-row fixture, zero held-out lexical coverage, fixed threshold .5, deterministic logistic fits not independent seeds. No full preregistered protocol, frozen EXP059 comparison, or full unit suite in this runtime. No production promotion. Retain all negative results.
