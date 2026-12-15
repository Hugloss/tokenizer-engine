# EXP058 — Trainable character, sound and ordered-context embeddings

[PR #106](https://github.com/Hugloss/tokenizer-engine/pull/106). Frozen before fit: source a2bfdcd822a352bb8a5b165a0df65143031e7b01, protocol 93a85e59dea6ddc92c0109962a4d84c6b96493ed. Same-scenario lexical pairing yes/no, not multiclass classification or entity identity.

## Data and method

384 first-party authored pairs, 192/72/120 train/dev/fresh test from 48/18/30 lexical families; 96 separately reported legacy EXP057 test pairs. Typed focus endpoints and family IDs are disjoint across fresh splits; all new focus endpoints disjoint from EXP057 test. Reuses EXP057 train families, augments them; different context family generator shares authored topic words across train/dev/test deliberately. No prior dev/test labels fit; historical test is already viewed, not independent confirmation. Lexical resource incomplete and co-designed, some test words linked. All labels stipulated scenario compatibility; not real historical aliases, Swedish word-sense gold, SNI or supplier taxonomy, normative sound, phoneme transcription or legal name identity.

Reuse EXP057 33 scalar features with TRAIN-only BPE/root counts; three separate train-vocab 192-column sparse banks (character, sound-inspired key character, directional context token/char/bigram). Binary L2 vectors, weight-shared 8-unit tanh projections per bank, symmetric |difference| and product, concatenate with scalar, 24-ReLU hidden softmax. Train end-to-end Adam 120 epochs seeds 0/17/123, checkpoint by DEV NLL; CPU affinity 0,1 and two BLAS threads. Unigram, pretrained embeddings, acoustic data and Torch not used. Prior fixed/linear are EXP056 methods on exact EXP057 scalar evidence refit on EXP058 training, not the old published weights. Scalar zero-mask stores same tensors but fewer active parameters; wide scalar 6626 vs rich 6650 (~0.36% fewer) is near-matched active-capacity control. No package/default change, runtime claim or promotion.

## All measured arms

Counts across three seeds reuse the same 120 or 96 rows, not independent samples. Threshold 0.5 tie reject. Balanced == ordinary on equal class support.

| Arm | Fresh accuracy | Correct by seed (/120) | Mean fresh NLL | Fresh FP / FN | Active params | Legacy accuracy (exploratory) |
|---|---:|---|---:|---:|---:|---:|
| scalar | 83.33% | [102, 97, 101] | 0.507748 | 40 / 20 | 866 | 77.08% |
| scalar_wide | 82.78% | [99, 100, 99] | 0.408901 | 40 / 22 | 6626 | 77.78% |
| prior_fixed | 83.33% | [99, 99, 102] | 0.395869 | 41 / 19 | 2270 | 76.74% |
| prior_linear | 82.22% | [102, 93, 101] | 0.583566 | 56 / 8 | 68 | 76.39% |
| rich | 81.67% | [100, 97, 97] | 0.471871 | 42 / 24 | 6650 | 76.39% |
| char_only | 80.56% | [97, 92, 101] | 0.484956 | 53 / 17 | 2794 | 73.26% |
| sound_only | 81.39% | [101, 94, 98] | 0.486557 | 43 / 24 | 2794 | 75.69% |
| context_only | 84.17% | [101, 101, 101] | 0.487209 | 40 / 17 | 2794 | 78.47% |
| minus_char | 83.89% | [104, 99, 99] | 0.473682 | 39 / 19 | 4722 | 79.17% |
| minus_sound | 84.72% | [102, 98, 105] | 0.456983 | 44 / 11 | 4722 | 77.78% |
| minus_context | 81.39% | [99, 98, 96] | 0.495203 | 48 / 19 | 4722 | 75.69% |
| guarded_rich | 82.22% | [100, 97, 99] | 0.444242 | 40 / 24 | reuses rich | 77.08% |

Full rich vs scalar 18 corrected /24 regressed on fresh, 12/14 on legacy. Full rich 81.67% vs scalar and prior fixed 83.33%; wide 82.78% and prior fixed 0.3959 NLL outperform rich 0.4719. Context-only 84.17% vs scalar 83.33%, and minus sound 84.72% is best observed top-1 on fresh, but neither a preselected winner nor statistical superiority. No test tuning. Context-only means original scalar evidence PLUS context embedding; every single-bank arm includes all original scalar evidence. Full rich has more active params than scalar; wide comparison controls capacity approximately. Guard rejects differing typed literal or mixed type only; corrects 2 decisions across three seeds on fresh and 2 on legacy, no forced accept. No unseen-identity safety claim.

| Fresh cohort | Scalar | Prior fixed | Wide scalar | Rich | Context only | Minus sound | Minus context |
|---|---:|---:|---:|---:|---:|---:|---:|
| compound | 60/60 | 60/60 | 60/60 | 60/60 | 60/60 | 58/60 | 58/60 |
| context | 30/60 | 30/60 | 30/60 | 30/60 | 32/60 | 32/60 | 30/60 |
| identifier | 58/60 | 60/60 | 60/60 | 58/60 | 60/60 | 60/60 | 54/60 |
| semantic | 44/60 | 44/60 | 44/60 | 33/60 | 42/60 | 43/60 | 39/60 |
| sound | 57/60 | 56/60 | 56/60 | 58/60 | 57/60 | 58/60 | 56/60 |
| spelling | 51/60 | 50/60 | 48/60 | 55/60 | 52/60 | 54/60 | 56/60 |

All full fresh models correctly handle simple compound join/split examples except ablations; compound join equality is explicit prior feature, not general compound interpretation. Full rich improves fresh spelling 55/60 from 51/60 scalar, sound 58/60 vs 57/60, but semantic falls 44/60 to 33/60. Context fails: scalar, prior fixed, wide and full rich accept every fresh ambiguous context pair (30/60, 30 false positives, no FN); context-only and minus-sound improve to just 32/60 (28 FP). No general contextual understanding. Weak supervised objective and cue distributions may explain dominance of same-form evidence; not causally established. Sound-inspired banks are usually overlapping heuristic key features and prefit char features, not actual learned phonetic transcription.

Test zero-bank sides character left/right 20/17, sound 20/25 (some protected literal, some OOV), context 0/0 (coverage not informative by itself). Old test context left/right 4/2. Row features and vocabulary in INPUTS_058.json.

## Exact observable feature collision bound

| Evaluation | Scalar distinct | Rich distinct | Scalar maximum correct | Rich-input maximum correct |
|---|---:|---:|---:|---:|
| Fresh 120 | 87 | 107 | 115/120 | 120/120 |
| Legacy 96 | 74 | 85 | 91/96 | 95/96 |

Computed from input vectors, before model learning: for rich bank input canonicalize each pair of side vectors unordered, as the shared tanh + difference/product is symmetric independently per bank. Sum majority label counts per exact input group. Fresh 1 mixed scalar group → 0 rich; unavoidable 5→0. Legacy 2→1 groups; errors 5→1. Legacy scalar distinct count differs from EXP057 (75) because BPE/root frequencies/lexical graph changed. These are dataset-specific oracle *upper bounds* from exact feature inputs, not trained prediction scores, no population/generative-language claim; learned representations may introduce new collisions. No model or threshold chosen on diagnostic outcomes.

## Explicit already-viewed historical transfer cases

All numbers correct out of 3 initializations on prior EXP057 test. Same training checkpoint evaluation after frozen protocol; this is exploratory since the names and labels were known from prior studies, not new independent gold.

| Expected alias | Refitted prior fixed | Scalar | Rich | Scalar + context |
|---|---:|---:|---:|---:|
| Örnar / Öhrnar | 3 | 3 | 3 | 3 |
| Örnar / Oernar | 3 | 3 | 3 | 3 |
| Växthuset / Vexthuset | 1 | 2 | 3 | 3 |
| Växthuset / W3xthuset | 1 | 3 | 3 | 3 |

Rich rejects both negative Växthuset/växthustaket and Växthuset/växthotell 3/3; false-accepts Örnar/öringar once. Scalar + context corrects all legacy spelling 48/48, full rich 41/48 vs scalar 45/48. In particular W3xthuset was already solved by the new scalar fit; improvement cannot be attributed uniquely to embeddings. Both skäl/själ and skäl/stjäl still falsely accepted by all four shown models at all seeds. All shown models accept the incompatible bilade examples. Legacy full rich overall 76.39% vs scalar 77.08%, not better. Prior EXP057 results not directly comparable because training data/resources/architecture differ.

## Next prospective question

A dedicated same-focus/context objective with balanced hard negatives and role-bound cue evidence, rather than joint lexical pair objective alone. Learn context equivalence and ambiguity with dedicated training, then combine with spelling/compound evidence. Use fresh families/test and compare specialized model to joint model; do not retune on these cases. Also separate type-aware identifier rejection. Need independent, rights-cleared natural Swedish and downstream classification to validate transfer.

## Reproduction

From repository root, NumPy 2.3.5/Python 3.12:

```sh
cd experiments/siamese_lexical_embeddings
export PYTHONPATH=../../src OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
PYTHONHASHSEED=0 taskset -c 0,1 python -m unittest -v test_model test_audit
PYTHONHASHSEED=123 taskset -c 0,1 python audit.py --replay
PYTHONHASHSEED=0 taskset -c 0,1 python benchmark.py --out /tmp/exp058
```

All input metadata and seed receipts byte-identical across hash seeds. Exact archive refit checks 33 fits, full probabilities, paired counts, resource/split and collision data. No full package/optional Torch tests or hosted CI. Exact numerical replay demonstrated only in measured environment.
