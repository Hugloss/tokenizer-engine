# EXP007 — Training-only Unicode gap prediction without oracle boundaries at test

**Status: completed synthetic engineering diagnostic; no tokenizer promotion.** Four pre-registered local fits completed (two gap predictors, a retrained EXP006 all-component classifier and a char-TFIDF reference). The frozen evaluation uses **432 training, 144 validation and 144 test compounds** from EXP006. The test contexts, full words and target pseudostems do not occur in training, but fixed *authored component-start cues* intentionally recur and make the task easier than natural language.

## Provenance

- Protocol was committed **before any fits** at [`9364185`](https://github.com/Hugloss/tokenizer-engine/commit/9364185fedbc221c7696086e445e89b75aa7d735).
- Frozen executable benchmark and five independent unit controls were committed at [`104c8ed`](https://github.com/Hugloss/tokenizer-engine/commit/104c8edd31dff146d3673fdc9b8237e677d61c9b). Local `git hash-object` matched GitHub blobs before fitting. The archived receipt independently hashes the EXP007 source and both reused EXP006 source files.
- Training uses **16,632** candidate character gaps, **1,080** positive boundary labels. Two logistic boundary models have 13,683 categorical window features each; only one uses correct training labels. A per-word shuffle preserves the exact positive-gap count but destroys the gap mapping. No held-out labels or boundaries enter the predictor at inference.
- Threshold 0.5 and decoder admitting only **two or three** internal gaps were frozen in the protocol, independent of each test word's true part count. Uniform heuristic cuts at 1/3 and 2/3 of total Unicode codepoint length. Every decoded segmentation reconstructs the original word/UTF-8 bytes.
- The oracle-trained all-slot task head uses 1,024 byte-histogram inputs and 3,075 logistic parameters, exactly as in EXP006. The independent character-TFIDF task reference uses 15,077 n-gram features and 45,234 logistic parameters. No parameter-matched claim against TF-IDF.
- Local runtime: Python 3.13.5, NumPy 2.3.5, scikit-learn 1.8.0, CPU affinity `[0, 1]`, thread limit 2. Fit seconds were retained but no timing comparison or speedup is claimed.

## Held-out segmentation results (n = 144)

| Method | Exact boundaries | Exact word rate | Gap precision | Gap recall | Gap F1 ↑ |
| --- | ---: | ---: | ---: | ---: | ---: |
| Learned, unbounded threshold | 112 | 77.78% | 90.68% | **100.00%** | 95.11% |
| **Learned, constrained 2–3 cuts** | **122** | **84.72%** | **94.10%** | 97.50% | **95.77%** |
| Shuffled boundary labels, threshold | 0 | 0.00% | 5.58% | 8.06% | 6.59% |
| Shuffled labels, constrained | 0 | 0.00% | 6.94% | 7.50% | 7.21% |
| Uniform 1/3 + 2/3 cuts | 0 | 0.00% | 25.00% | 20.00% | 22.22% |

Learned, constrained exact match by length: **59/72 three-part**, **63/72 four-part**. On the untouched validation cohort it scores **127/144 exact**, **96.71% F1**. The unbounded learner gets all 360 test gold gaps but also makes 37 extra cuts; the bound removes many false positives while missing 9 gold cuts. This is a fixed decoder tradeoff, not tuned using test results.

## Held-out classification after each segmentation

| Boundary input | Correct / 144 | Accuracy | Log loss ↓ | 3 parts / 72 | 4 parts / 72 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Oracle | 143 | 99.31% | 0.1824 | 71 | 72 |
| **Learned boundaries** | **140** | **97.22%** | **0.2351** | 69 | 71 |
| Shuffled-boundary predictor | 86 | 59.72% | 0.9965 | 44 | 42 |
| Uniform equally spaced | 95 | 65.97% | 0.6917 | 71 | 24 |
| Char TF-IDF (needs no boundaries) | **144** | **100.00%** | 0.1840 | 72 | 72 |

The 143/144 oracle and 144/144 TF-IDF rows exactly reproduce the EXP006 deterministic task comparison, an additional internal consistency check. Learned-boundary inference is 3 examples below oracle classification and 4 below the unsegmented TF-IDF reference. Weak boundaries can still retain some cue information and yield above-chance classification, so the shuffled-boundary result must not be interpreted as a complete loss of lexical information.

### Validation, independent of test

| Boundary policy | Exact / 144 | F1 ↑ | Classifier correct / 144 |
| --- | ---: | ---: | ---: |
| Learned, constrained | 127 | 96.71% | 136 |
| Shuffled, constrained | 0 | 4.41% | 85 |
| Uniform | 0 | 22.22% | 98 |
| Oracle | 144 | 100.00% | 144 |
| Char TF-IDF | not applicable | not applicable | 144 |

## Evidence and repeatability

- [Pre-fit protocol](PROTOCOL_007.md), [frozen source](benchmark.py), [unit tests](test_experiment.py).
- Original full raw **17,307-byte** receipt is committed losslessly as [`receipt_007.json.xz`](receipt_007.json.xz), original SHA-256 `f19d38cf1f22747c19d1565c985dd4e312f103e212ce4ffb0cfa252aec0583d4`, compressed **2,312-byte** XZ SHA-256 `e66b02b3c5124c64accd04a72df2b28eb730ab989618c5fbc66ab204ddbe2528`.
- [Independent receipt auditor](audit.py) checks source and archive fingerprints, fitting counts, exact boundary match, total/per-count micro F1/precision/recall, classification supports and proper log-loss arithmetic. [Corruption controls](test_audit.py) reject incomplete metric grids, false source hashes and altered boundary/task totals.
- **10/10 focused local tests PASS**, 0 failures/errors/skips; no GitHub Actions training and **full repository suite not run**. Replay with exact optional dependencies from EXP006:

  ```bash
  python -m pip install -r experiments/interior_identifiability/requirements.txt
  cd experiments/learned_boundaries
  PYTHONPATH=.:../interior_identifiability python -m unittest discover -s . -p 'test_*.py' -v
  PYTHONPATH=.:../interior_identifiability python audit.py
  PYTHONPATH=.:../interior_identifiability taskset -c 0,1 \
    env OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 OMP_NUM_THREADS=2 \
    python benchmark.py --source-commit 104c8edd31dff146d3673fdc9b8237e677d61c9b --output new_local_receipt_007.json
  ```

## Interpretation and limitations

EXP005 could not reveal information value of interior constituents; EXP006 showed the difference with oracle cuts; EXP007 confirms that a supervised gap detector can recover much of the EXP006 performance **without oracle test boundaries**, on a fixture with intentionally obvious role-start cues. The exact boundary model, class predictor and source strings are noncausal, task-specific research consumers, **not a trainable production tokenizer**. Char TF-IDF still attains 100% task accuracy with no segmentation, so there is no verified gain against an established baseline.

Next study: acquire rights-verified real Swedish compounds from external resources, distinguish analyzer-produced weak boundaries from reviewed gold truth, enforce dictionary/lemma/corpus-source-disjoint splits, measure segmentation quality and boundary uncertainty. For actual generative-AI tokenizer comparisons, benchmark UTF-8 round trip, fertility, byte compression and **causal next-byte bits-per-byte** at matched token/parameter budgets rather than relying on classification proxies.
