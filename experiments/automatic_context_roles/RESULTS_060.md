# EXP060 — Automatic source-bound contextual role extraction

**Status:** mixed positive component evidence, synthetic only; no promotion.
[Preregistered protocol](PROTOCOL_060.md), [aggregate receipt](receipt_060.json),
[manifest and source pins](MANIFEST_060.json).
Protocol commit `b306fd3d4f5c5c56d3c17fda6202e7495a2c93b3`, frozen
implementation `e95a3c008a4ed63cd3a56409fc70d796351bb879`; ready PR #113 opened before fitting.

## Evaluation

442 authored raw mentions in 34 focus families: 208 TRAIN, 78 DEV, 156 TEST.
144 test pairs (72 known-answerable, 24 unknown-cue binary labels and
48 unsupported cases). All test focus families disjoint from current TRAIN/DEV
and held-out context focus of EXP057–059. Topic cues intentionally reuse the
EXP059 TRAIN vocabulary for transfer. Three seeds (0, 17, 123); 384 weights
per role model. Exactly one provided focus span and raw text at inference.
Gold support/exclusion roles, family, phenomenon and pair label are not input
to the extractors. Explicit null is a valid result. No threshold tuning on test.
All counts below pool three runs of the **same** holdout, not 3 independent
samples. Oracle is supplied annotated roles and is not an automatic model.

| Arm | Exact incl. null /468 | Answerable exact /324 | Unsupported false role /144 | Pair safe /432 | Pair raw /432 | Known correctly answered /216 |
|---|---:|---:|---:|---:|---:|---:|
| Rule | 216 | 72 | 0 | 240 | 168 | 24 |
| Raw argmax | 237 | 147 | 54 | 273 | 201 | 75 |
| Raw selective | 210 | 120 | 54 | 246 | 174 | 48 |
| Structured argmax | 414 | 273 | 3 | 381 | 309 | 165 |
| Structured selective | 414 | 273 | 3 | 381 | 309 | 165 |
| Unbounded structured argmax | 421 | 277 | 0 | 385 | 313 | 169 |
| Unbounded structured selective | 400 | 256 | 0 | 370 | 298 | 154 |
| Supplied spans oracle | 468 | 324 | 0 | 432 | 360 | 216 |

Safe pair correctness treats unknown-cue cases as abstain; raw pair correctness
uses their binary stipulated labels. All 165 answered known pairs from bounded
structured ranker correct, with 51 missed known pairs. All 169 answered known
pairs from unbounded argmax correct, with 47 missed. The raw ranker has
18 unsafe pair answers on unsupported/OOV cases across seeds; other arms zero.
No selected role pair crossed the explicit local scope in these data, even
without the imposed extraction boundary; the downstream scope guard remained
on for every arm. Do not infer that the learned boundary is safe on real text.

## What worked, what did not

- With marker/grammar features, role accuracy including correct null rose
  from raw argmax 237/468 (50.64%) to bounded structured 414/468 (88.46%).
  Safe contextual decisions rose from 273/432 (63.19%) to 381/432 (88.19%).
  These are combined feature changes, not isolated causal effects of one feature.
- Unbounded argmax slightly outperformed bounded structured in this fixture
  (421/468 role, 385/432 safe pairs); no benefit of explicit candidate locality
  demonstrated here. Unbounded argmax is not the DEV-selected selective model.
  The selected boundary restriction and downstream scope validation are separate.
- DEV confidence cutoffs (raw .50; structured and unbounded .35, all seeds)
  did not improve TEST and worsened raw and unbounded variants. Retain argmax
  and selective outcomes. No test threshold fix.
- Repeated families remain the principal bottleneck: bounded structured
  30/72 exact for repeated mentions; many `syftar på … och inte …` clauses
  selected null even when local and unambiguous. Paraphrase 63/72;
  same-cue 72/72. A repeated focus and novel template are intertwined in this
  fixture, not an isolated repetition effect.
- Same normalized cue assigned both roles (`kedja gäller vattnet inte vattnet`)
  was extracted incorrectly by bounded structured in all seeds (3 failures);
  the downstream vector guard rejected it. Preserve this failure, do not
  present extraction as contradiction-safe.
- Known-cue answer accuracy on emitted decisions is 165/165 for bounded
  structured, but raw correctness across the full denominator only 309/432
  (71.53%); OOV remains unsupported. Avoid quoting selective accuracy alone.

This is authored, template-based scenario compatibility, **not authentic
Swedish word-sense gold**, whole-document parse, independent natural-language
generalization, pronunciation learning or real SNI/parts classification. The
choice of topics and grammar is co-designed; exact after-focus words only,
single-token role cues, 16-token limit, punctuation/casefold boundary rules,
not general syntax. Pair styles match within pair construction, but the
repeated-focus location alternates with index, so layout can be correlated with
label within a family; no independence or causal boundary claim. Three seeds
measure initialization variation only. No package defaults changed.

## Reproducibility

Exact Git source identity checked against the frozen branch and prior source
blobs before fitting. Local CPU affinity 0,1, BLAS threads two.
First run and repeat under PYTHONHASHSEED=0/123, 9 role fits + 3 previous
EXP059 metric reconstructions per run; all five raw JSON files byte-identical.
Each prior reconstruction matches archived test probabilities, epoch, TRAIN
and DEV losses exactly. Candidate probability arrays and spans, exact source
byte offsets, every role/pair decision and all shortcomings retained in
gzip archives. Audit reconstructs all 3,744 role and 3,456 pair rows and
summaries, rejects damaged archives, and supports full refit.

```sh
cd experiments/automatic_context_roles
export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONHASHSEED=123
taskset -c 0,1 python -m unittest -v test_experiment test_audit
taskset -c 0,1 python audit.py --refit
```

No hosted CI. The next controlled study should separately vary focus
repetition, marker syntax, noun length and unknown-role cues, with a different
set of focus families and templates. Learn polarity and evidence selection
without making focus identity or marker spelling part of the compatibility
representation. Independent natural Swedish labels remain necessary.
