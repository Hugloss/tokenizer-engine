# EXP006 — Interior-component information and boundary sensitivity

**Status: completed synthetic diagnostic; no tokenizer promotion.** All **five** pre-registered classifier fits completed, together with two additional test-time boundary ablations on the frozen `all` fit. This is a deliberately constructed information-availability problem, not an experiment on natural Swedish morphology, learned segmentation or causal language modeling.

## Provenance and design

- Protocol was committed **before any fits** at [`7ebfdbabb`](https://github.com/Hugloss/tokenizer-engine/commit/7ebfdbabb8d27a94fc5b7dc77e3b4ed228fba5fa).
- Frozen executable source and tests at [`3190708`](https://github.com/Hugloss/tokenizer-engine/commit/3190708ba22062102f8b258a4784ee5f54c12419); local `git hash-object` values matched GitHub blob SHAs for `benchmark.py`, `fixture.py` and `test_experiment.py` before fitting.
- 120 disjoint synthetic contexts (72 train, 24 validation, 24 test), **432 training, 144 validation and 144 test** examples. In each context, exactly three alternative target interiors carry three different authored accented spelling cues (`åra`, `öka`, `äta`); endpoints and any neutral second interior are held fixed.
- The 3-part and 4-part groups are balanced: 72 test examples in each. Complete forms and target pseudostems do not overlap train / validation / test; the three cues deliberately **do** recur across partitions. This is a learnable spelling-pattern test, not previously unknown semantics.
- Five fits total, one deterministic seed/parameter configuration per arm, no model selection or test-informed retuning. 2 CPU-affinity cores `[0,1]`, numerical thread limit 2, `numpy 2.3.5`, `scikit-learn 1.8.0`, Python 3.13.5. Times are not compared as benchmarks.

## Test results (all cohorts fixed before fitting)

| Arm | Correct / 144 | Accuracy | Log loss ↓ | 3 parts / 72 | 4 parts / 72 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ends (only first + last) | 48 | 33.33% | 1.0986 | 24 | 24 |
| Global byte histogram | 123 | 85.42% | 0.6461 | 63 | 60 |
| **All component slots** | **143** | **99.31%** | **0.1824** | **71** | **72** |
| Char TF-IDF + logistic regression | **144** | **100.00%** | 0.1840 | 72 | 72 |
| All slots, shuffled training labels | 45 | 31.25% | 1.1438 | 22 | 23 |

Uniform chance accuracy is **33.33%**, uniform multiclass log loss **ln(3) = 1.0986**. For the first three arms, both input arrays have exactly **1,024 feature columns** and the logistic classifiers each allocate **3,075 coefficients including biases**; the independent TF-IDF reference uses 15,077 n-gram features (45,234 logistic coefficients). Comparisons with TF-IDF are not parameter-matched.

The end-only 33.33% is a **mathematical ceiling by construction**, since each fixed endpoint pair corresponds to every class exactly once; it is not evidence that endpoint models fail at real language understanding. The all-component model exploits a deliberately visible interior cue. Char TF-IDF achieves one additional correct held-out example; EXP006 provides no evidence of improved accuracy over the established baseline.

### Same fitted all-component classifier under boundary changes

| Test-time boundaries | Correct / 144 | Accuracy | Log loss ↓ | 3 parts / 72 | 4 parts / 72 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Authored oracle boundaries | 143 | 99.31% | 0.1824 | 71 | 72 |
| Move first interior boundary right **one Unicode codepoint** | 105 | 72.92% | 0.6857 | 53 | 52 |
| Move it across **all three cue codepoints** | 47 | 32.64% | 1.3404 | 24 | 23 |

Moving the cut retains the original UTF-8 bytes and full word; it only changes what the model sees in each slot. This is a targeted stress test with *label-informed* displacement lengths, **not an evaluation of a deployed boundary predictor**. The strong degradation justifies isolating boundary prediction quality in the next experiment.

### Training and validation checks

- `ends`: train 144/432; validation 48/144; test 48/144. The mathematical limit holds.
- `all`: train 432/432; validation 144/144; test 143/144.
- `global`: train 400/432; validation 136/144; test 123/144.
- `char_tfidf`: train 432/432; validation 144/144; test 144/144.
- `all_shuffled`: train 134/432; validation 46/144; test 45/144.

Negative results, including the incorrectly labeled control and all boundary ablations, are retained without filtering.

## Evidence and replay

- [Full frozen protocol](PROTOCOL_006.md); [fixture](fixture.py), [benchmark](benchmark.py), [controls](test_experiment.py).
- **Original full JSON receipt:** `receipt_006.json.xz` losslessly compressed and **committed with the PR**; uncompressed JSON SHA-256 `44b3887877750b577d9c78ecf8577353a0b09e07e9e9d6d72d1ecb47da8e70c0` (11,726 bytes); deterministic XZ SHA-256 `a68fa68f8166492eeaf6fb09834a87869182b3989adf7b1ecb5fae3ba191b0fc` (1,548 bytes).
- `python audit.py` independently checks archive and original evidence hashes, frozen source bytes, fixture regeneration, cohort denominators, per-count loss/count reconciliation and exactly five completed fits. Negative-control tests deliberately corrupt evidence.
- Re-run the fitting **to a different output path** (never overwrite archived results):

  ```bash
  cd experiments/interior_identifiability
  python -m pip install -r requirements.txt
  PYTHONPATH=. python -m unittest discover -s . -p 'test_*.py' -v
  python audit.py
  taskset -c 0,1 env OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 OMP_NUM_THREADS=2 \
    python benchmark.py --source-commit 3190708ba22062102f8b258a4784ee5f54c12419 --output new_local_receipt.json
  ```

- **10/10 focused tests passed locally** with two CPU-affinity cores, zero skips or failures. Full repository qualification was **not run**, and no GitHub Actions were used. A clean checkout requires the optional numpy, scikit-learn, and threadpoolctl dependencies for these experimental scripts.

## Interpretation and next question

EXP005 could not evaluate an interior-dependent target because all its middle components were label-neutral. EXP006 demonstrates an all-component representation can retain useful interior signals under a controlled synthetic test, while also showing that: (1) a standard char n-gram classifier can perform just as well, and (2) boundary errors can destroy the advantage. EXP006 does **not** isolate the specific EXP005 neural pooling architecture and makes **no** tokenizer, language-model perplexity, Swedish morphology or semantic OOV improvement claim.

**Next experiment:** independently licensed Swedish compounds, dictionary-disjoint holdout, external or learned boundaries *without oracle cues at evaluation*, and separate segmentation F1, token fertility/byte cost, reversible UTF-8 and causal next-byte bits-per-byte comparisons. Preserve the baseline; no release promotion from these results.
