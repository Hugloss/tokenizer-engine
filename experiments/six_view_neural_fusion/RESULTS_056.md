# EXP056 — Six-view neural fusion results

PR #99, frozen source 1a8463334f640fc6667d2971b58bb315d62a7e63, protocol preregistered before implementation and fit. The ready-for-review PR was opened before the benchmark. This is a supervised classification/sense-selection prototype, not a trained generative tokenizer, entity matcher or production classifier.

## Measured setup

600 first-party authored rows: activity 180 train/18 dev/42 test, parts 180/18/42, sense 72/16/32. All source IDs and typed word sets/ordered sequences split-disjoint (within task); training roots and contexts deliberately recur across splits. External authored lexical links include held-out surfaces, are co-designed with probes, and provide both candidate senses for ambiguous forms; not independent lexical transfer. No actual SNI codes, supplier classes, or independent Swedish gold. Caller tokenization/typed IDs/focus are supplied, not inferred. Feature vocabularies and BPE/root statistics train-only.

Six distinct binary L2-normalized input banks, trainable 12-unit ReLU projections per view, 24-unit fused hidden layer and softmax; train separately for each task. Adam 120 epochs, train-only gradients, development NLL checkpoint, 3 random seeds. All 81 fits on CPUs 0,1 with two BLAS threads; exact repeat under PYTHONHASHSEED=123 (vs 0). No time measurement or package/default change. NumPy reference MLP; no Torch dependency or saved checkpoints. Sound features are heuristic signatures, not IPA or speech recognition; BPE is word-local train-fitted character BPE, not Unigram or SentencePiece.

## All nine arms

Each cell: average top-1 accuracy (correct / 3 × held-out cases), mean test NLL. Macro equals ordinary accuracy here because classes have equal support. Every arm and every initialization appears in receipts; counts across seeds are repeated outcomes on the **same** examples, not independent samples.

| Arm | Activity | Parts | Word sense |
|---|---:|---:|---:|
| bpe_only | 58.73% (74/126), 1.328679 | 29.37% (37/126), 1.711312 | 85.42% (82/96), 0.375164 |
| full | 88.89% (112/126), 0.430698 | 71.43% (90/126), 1.038041 | 100.00% (96/96), 0.000012 |
| linear_all | 78.57% (99/126), 0.587350 | 73.02% (92/126), 0.627635 | 100.00% (96/96), 0.011785 |
| minus_bpe | 91.27% (115/126), 0.284171 | 74.60% (94/126), 0.662548 | 100.00% (96/96), 0.000009 |
| minus_compound | 85.71% (108/126), 0.514577 | 59.52% (75/126), 1.478375 | 100.00% (96/96), 0.000023 |
| minus_spelling | 85.71% (108/126), 0.650796 | 60.32% (76/126), 1.643846 | 100.00% (96/96), 0.000022 |
| minus_sound | 82.54% (104/126), 0.529218 | 73.02% (92/126), 1.005798 | 100.00% (96/96), 0.000014 |
| minus_semantic | 77.78% (98/126), 0.769974 | 62.70% (79/126), 1.346502 | 100.00% (96/96), 0.000012 |
| minus_context | 88.89% (112/126), 0.483306 | 59.52% (75/126), 1.407740 | 93.75% (90/96), 0.109659 |

Full vs BPE-only paired improvements/regressions: activity 38/0, parts 56/3, sense 14/0 (aggregated over 3 seeds). Full correct counts activity [38,36,38]/42, parts [36,26,28]/42, sense [32,32,32]/32, seed order 0/17/123. Full six-view MLP active parameters 6,606 / 6,282 / 8,228 versus BPE-only 1,230 / 1,242 / 1,304 active; stored shape matched for masks, not matched active capacity. Linear six-view has 2,322 / 2,160 / 4,144. Thus BPE-only comparisons do not isolate representation from model capacity.

## Negative results and precise scope

- Removing BPE improved both activity (91.27% vs 88.89%) and parts (74.60% vs 71.43%); removing sound improved parts (73.02% vs 71.43%). These are post-hoc descriptions, not selected winners.
- Six-view linear slightly beats full parts accuracy (73.02% vs 71.43%) and NLL (0.6276 vs 1.0380); same 100% authored WSD accuracy; neural architecture helps activity (88.89% vs 78.57%). Do not assume deeper networks automatically help.
- Parts full synthetic compound 21/21 vs 7/21 BPE-only, but variant-compound 3/12 vs 1/12, semantic 7/18 vs 6/18 (linear 16/18), and exact identifier 8/18 vs 3/18. Exact identifier values are retained as typed features; class prediction can still get them wrong. No automatic entity merging or accepted synonym substitution.
- Activity spelling 13/18 vs 9/18, sound 13/15 vs 8/15, semantic 18/24 vs 5/24. Context branch zero-feature coverage on 37/42 activity and 39/42 parts cases, because contexts often intentionally novel. Semantic branch all-zero on 29/42 and 32/42 respectively. These misses remain in the row receipts. No confidence threshold or unknown class evaluated.
- Sense 100% is on only 32 unique authored tests, with recurring cues learned from training; dropping context yields 90/96 across seeds, all other individually dropped views still 96/96. Not general WSD or real language understanding.
- Named example W3xthus was included (not the exact W3xthuset/Vexthuset/Växthuset trio; Örnar/Öhrnar not in this class set). The original candidate evidence is unchanged. Need explicit variant-family / collision tests and unseen-family holdout before deployment.
- No statistical superiority claim, no production promotion and no private gold access. Next prospective experiment should isolate input-type-aware spelling/compound composition, protect unseen/colliding IDs, compare equal-active-capacity branches and linear models, then use untouched real domain examples.

## Reproduction / evidence

From repository root, with NumPy 2.3.5 and Python 3.12:

```sh
cd experiments/six_view_neural_fusion
export PYTHONPATH=../../src OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
PYTHONHASHSEED=0 taskset -c 0,1 python -m unittest -v test_model test_audit
PYTHONHASHSEED=123 taskset -c 0,1 python audit.py --replay
PYTHONHASHSEED=0 taskset -c 0,1 python benchmark.py --out /tmp/exp056
```

All test rows, class mappings, coverage, selected development epochs, exact prediction indices, paired outcomes, parameters, full-precision aggregate scores and row probabilities rounded to 12 decimal places are retained in seed receipts. Verification manifest pins exact measured source bytes and original receipts. Audit checks row alignment, probabilities, scores, paired counts, source hashes and summary; optional replay checks exact full decoded objects. Cross-platform BLAS differences may change float bytes; exact replay demonstrated only in the measured environment.
