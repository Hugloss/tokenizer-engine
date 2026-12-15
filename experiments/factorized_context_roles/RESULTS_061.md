# EXP061 — Factorized polarity and factorial mention-local generalization

[Protocol](PROTOCOL_061.md), [aggregate receipt](receipt_061.json),
[manifest and source pins](MANIFEST_061.json). Preregistration
`70f48a859892753916c031b90c1b90c2c646f5f5`, frozen implementation (prior to
fit) `c1273559ad31afecd0d2ae2cbea9caf7109ca755`, ready PR #114. No production changes.

990 raw authored mentions (396 TRAIN, 198 DEV, 396 TEST), 30 focus families
(12/6/12), 384 test pairs from 12 held-out families. All test wording
templates are held out from TRAIN and DEV in EXP061. 288 answerable pair
scenarios per seed (216 known-cue and 72 OOV), 96 unsupported. All three
layouts crossed within each family, wording and label, with identical
cue identities, polarity and bounded scope. Scope equality is a
construction/control, not learned invariance. Both cue spans or null
predicted from raw text plus exact focus span; supplied role oracle is
not an automatic arm. Three seeds repeat the same test examples (not
three independent holdouts). Topic vocabulary and operator categories
are co-designed, no natural WSD/classification evidence.

## Frozen and fitted models

Counts pooled over seeds, exact role/null on 1,188 mentions; 900
answerable including anchors; 288 unsupported. Safe pair accuracy over
1,152 decisions, where OOV expected abstain; raw pair accuracy retains
OOV stipulated binary labels. Known denominator 648.

| Arm | Exact incl. null | Answerable exact | False roles on unsupported | Safe pairs | Raw pairs | Known correct/answered |
|---|---:|---:|---:|---:|---:|---:|
| Rule | 324 | 36 | 0 | 504 | 288 | 0/0 |
| Frozen EXP060 argmax | 972 | 684 | 0 | 984 | 768 | 480/486 |
| Frozen EXP060 selective | 756 | 468 | 0 | 822 | 606 | 318/324 |
| Refit raw argmax | 927 | 669 | 30 | 786 | 570 | 282/288 |
| Refit raw selective | 927 | 669 | 30 | 786 | 570 | 282/288 |
| Refit structured argmax | 972 | 684 | 0 | 984 | 768 | 480/486 |
| Refit structured selective | 972 | 684 | 0 | 984 | 768 | 480/486 |
| Refit unbounded argmax | 768 | 480 | 0 | 834 | 618 | 330/336 |
| Refit unbounded selective | 756 | 468 | 0 | 822 | 606 | 318/324 |
| Factorized argmax | 1188 | 900 | 0 | 1140 | 924 | 636/648 |
| Factorized selective | 756 | 468 | 0 | 822 | 606 | 318/324 |
| Factorized guarded argmax | 1188 | 900 | 0 | 1140 | 924 | 636/648 |
| Factorized guarded selective | 756 | 468 | 0 | 822 | 606 | 318/324 |
| Supplied spans oracle | 1188 | 900 | 0 | 1140 | 924 | 636/648 |

The primary predeclared argmax comparison improves exact role/null
from 972/1188 (81.82%) to 1188/1188 (100%), and safe pair correctness
from 984/1152 (85.42%) to 1140/1152 (98.96%), matching supplied roles
on this set. Raw correctness 924/1152 (80.21%); 216 unknown-cue test
pairs across seeds correctly abstained for safety, not solved. All arms
had zero out-of-scope selected spans and zero unsafe pair decisions
after the unchanged downstream guard. This doesn't establish general
safety. No new lexical metric trained on TEST.

## Crossed layout and wording

Exact role counts, excluding anchors/unsupported, per layout (288 pooled
rows per column):

| Arm (argmax) | Single | Target first | Target second |
|---|---:|---:|---:|
| Frozen/structured | 216 | 216 | 216 |
| Raw | 216 | 216 | 216 |
| Unbounded | 144 | 156 | 144 |
| Factorized | 288 | 288 | 288 |

Across all layouts per wording (216 rows pooled):

| Wording | Structured | Unbounded | Factorized | Factorized selective |
|---|---:|---:|---:|---:|
| anknyter till P och ej N | 216 | 216 | 216 | 0 |
| förknippas inte med N utan P | 216 | 12 | 216 | 0 |
| betecknar P dock inte N | 0 | 0 | 216 | 216 |
| relateras till P hellre än N | 216 | 216 | 216 | 216 |

Factorized role-local category features recovered the held-out wording
where structured failed. This is a joint feature-design comparison:
operator categories (including some connective synonyms) are manually
declared before fitting, not learned POS or independently unseen
grammar. Binary features normalized over the candidate, so factorization
describes the feature construction, not independent probability heads.
The factorized model does not see cue word identity, though equality of
normalized words is a feature and candidate metadata retains spans.

Unbounded versus bounded retrained structured is negative here
(768 vs 972 roles), unlike EXP060. Layout-specific difference is not
uniform: target-first adds 12 correct relative to its single/target-second
layouts; unbounded training changes the model for all layouts, so
this is not solely an inference scope ablation. Bounded predictions are
identical across layouts by construction and the repeated-word scope
heuristic, not evidence of learned discourse handling. Do not select
an unrestricted parser from EXP060 alone.

## Negative results and the remaining semantic limit

- DEV factorized cutoff selected .65 in all seeds; on test it discards
  432 otherwise correct roles, lowering safe accuracy from 98.96% to
  71.35% despite correct nulls. The fixed structural guard changes
  zero decisions (all reasons zero) in this fixture. Do not deploy the
  argmax on the basis of test selection, or retune threshold on TEST.
  All arms and failures preserved.
- Seed-specific safe pair counts for factorized (and oracle) are
  384/384, 372/384, 384/384. All 12 errors from seed 17 are known-cue
  pairs in the **länk** family, six orientations across each of two
  wording templates/three layouts: support for transport versus music
  reverses near 0.5. Example `länk anknyter till bilen och ej konserten`
  p=0.48604986411866213 despite stipulated same; swapped roles
  p=0.5141735463333571 despite stipulated different. Correct extraction
  is not enough for correct compatibility prediction. Oracle exhibits
  exactly the same failures. These are stipulated scenarios, not actual
  meanings of länk. A new compatibility study should independently vary
  known and unknown cue coverage, train a more robust semantic metric,
  and evaluate calibrated abstention on fresh data.
- The raw model made 30 false role outputs on unsupported inputs
  (subsequent metric guard abstained). No claim that all false role
  outputs in general can be safely handled by that guard.

## Verification

Frozen code and all twelve prerequisite Git blobs checked before
training. CPU affinity 0,1; numerical threads 2. Two full passes under
hash seeds 0 and 123, four new role fits per seed plus exact recreation
of original EXP060 structured model and EXP059 signed role metric.
Both frozen models verified against original test probabilities and
fit metadata, not used for tuning. All five raw JSON files byte-identical.
XZ-packed row-level receipts retain all candidate probabilities,
selected and raw spans, byte offsets, cutoff decisions and negative cases.
Audit reconstructs 16,632 role rows and 16,128 pair rows and every cross-tab,
verifies source/digests, rejects corruption and supports full refit.

```sh
cd experiments/factorized_context_roles
export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONHASHSEED=123
taskset -c 0,1 python -m unittest -v test_experiment test_audit
taskset -c 0,1 python audit.py --refit
```

No hosted CI, no source-backed independent Swedish WSD, no compound,
pronunciation, SNI or spare parts classifier validation. No package or
default changes. All results kept as mixed synthetic evidence.
