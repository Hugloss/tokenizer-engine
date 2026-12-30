# Private Swedish compound qualification — #189

## Decision

**No production promotion.** The selected opt-in research policy
`guarded_conservative` improves CompoundPiece and Lexin exact boundary
recognition and EMEA false splits, but EMEA positive recognition regresses,
and the initial frozen linked-entry pair arm has no eligible confusable
pairs. The producer configurations and main APIs/defaults are unchanged.
No attempt was made to tune on the consumed #188 reference-heldout or on
any of the new validation outcomes.

Source index ownership: data-index #520 (CompoundPiece) and #522 (Lexin and
EMEA), with exact canonical catalog and intake SHA-256 commitments in the
freeze receipts. Data-acquisition native byte-verification receipts bind
each approved original; externally supplied publisher bytes were verified
locally using its existing API, not a new consumer downloader. Source
approvals cover private evaluation and aggregates only, with no training
or publisher rows in Git. CompoundPiece is automatic Wiktionary extraction
(shared lineage); Lexin is editorial boundary marking, not an independent
human reannotation of this model; EMEA is independently author-annotated,
with the annotation licence not independently established. Do not equate
surface novelty with complete lexical-family or history independence.

## Selection and evidence

- `compoundpiece_freeze.json`: producer 547e2d64, registered in PR comment
  8231952826 before inference. 1,108 positive/567 negative development;
  228/11 validation, strict 1/11. The original source-coverage thresholds
  fail: score only as a diagnostic, not expert or independent-origin gold.
- `compoundpiece_development.json`: five fixed arms, derivation-veto
  baseline only passed the joint split guard. Preserve all rejected arms.
- `editorial_freeze.json`: producer c82aa3d0, registered in PR comment
  8232199326 before the new guarded development. Same previous CP freeze;
  new source-level exclusion of all CP publisher target/constituent
  vocabulary, exact prior lexical exposure, primary graph targets,
  narrowed reserved/excluded constituent families and cross-source
  duplicate targets. Strict constituent-disjoint is a subset, not a
  second independent vote. For EMEA conservative exact negative matching
  also excludes 152 nonidentical-case annotation rows; nonreversible and
  conflicting cases are separately accounted for.
- `guarded_development.json`: four added guarded configurations, using
  the *same* CP development and prior C8 development only. No added
  morphological truth assertions; existing suffix inventories can veto
  a competing compound hypothesis but cannot prove derivation.
  Selected `guarded_conservative`: 381/1,108 exact vs 124/1,108 plain
  baseline; 29/567 negative splits vs 19 plain/14 baseline-veto; 33/1,245
  derivation splits vs 70 plain/36 baseline-veto. The more aggressive
  allomorph arm failed the derivation guard. Selection committed before
  validation in PR comment 8232261033.
- `editorial_score.json`: the one consumed validation evaluation (both
  original CP and editorial arms), exact candidate identity and paired
  gains/losses. The primary #188 heldout was never scored.

| Source/stratum | Positive n | Exact baseline → guarded | Recognized baseline → guarded | Negative n | False splits baseline → guarded |
|---|---:|---:|---:|---:|---:|
| CompoundPiece surface | 228 | 18 → 71 | 30 → 86 | 11 | 1 → 1 |
| CompoundPiece strict | 1 | 0 → 0 | 0 → 0 | 11 | 1 → 1 |
| EMEA surface | 28 | 2 → 1 | 6 → 2 | 136 | 10 → 7 |
| EMEA strict | 12 | 0 → 0 | 3 → 0 | 136 | 10 → 7 |
| Lexin surface | 343 | 40 → 124 | 65 → 151 | 0 | n/a |
| Lexin strict | 26 | 4 → 6 | 8 → 8 | 0 | n/a |

The false split count cannot be read as successful simplex classification:
EMEA unknown negative outputs 103 → 107 of 136, and 7 false splits remain.
Exact boundary paired gains/losses are 57/4 for CP, 89/5 for Lexin, 0/1
for EMEA. The strict subsets reuse their parents' negative controls.
The promotion gate remains failed independently of any later lexical
identity cohort: EMEA positive support 28 vs 100 required; loss instead
of gain on EMEA; initial linked-pair support 0. No error rate is inferred
from the empty pair denominator. Source labels and exact boundary
criteria differ; do not pool them to hide regression or absent support.

## Reproducibility

Use exact committed producer sources, 2 CPU cores and the verified
originals held privately under their source-specific authorization.
`compound_qualification_replay_20261230.py` is a post-run source-only
adapter that reconstructs both freezes from the prior manifests, pinned
index catalog snapshots, receipt-bound originals and authored exposure.
It never infers again on the consumed reference or validation sets.
`compoundpiece_qualification.py` and
`compound_editorial_qualification.py` implement the fixed model-free
selection, research arms and aggregate scoring used for the campaign.

Receipt-only verification (no original data or inference):

```bash
PYTHONPATH=src:. taskset -c 0,1 python -m experiments.verify_compound_qualification experiments/compound_qualification_20261230
```

The independent arithmetic/commitment verifier checks paired deltas,
denominators and fixed candidate selection and saves `review.json`.
This is a technical review, not a new expert linguistic annotation.
No hosted Actions; local two-core execution. Full available standard
library test suite: 886 passed (3 modules requiring unavailable PyTorch
explicitly excluded; initial attempted run recorded 2 Torch import
errors and excluded one module). Synthetic fixture tests separately.
