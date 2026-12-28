# EXP063 independent receipt audit (issue #157)

**Audit date:** 2026-12-28. **Auditor:**
[`independent_audit.py`](independent_audit.py) — stdlib-only
recomputation of arm metrics, paired gain/loss, bootstrap CIs
(10,000 resamples, seed 63) and the A3 derivation guard directly
from the receipt's per-row predictions. It imports neither
`harness`, `exp063_runner` nor `tokenizer_engine`, removing the
shared-helper weakness recorded in
[RESULTS_063.md](RESULTS_063.md). This document contains
**aggregate metrics only**; no row-level predictions, surfaces
or hashes are published here.

## Inputs verified

- Originals: CoDeRooMor v.01 (TOK-D001, CC BY 4.0), acquired
  through data-acquisition under the 2026-12-22 licensing
  decision (EXP063 evaluation only). Both views verified
  against the data-index pins according to the original report.
  Acquisition receipts and individual input digests stay private.
- Receipt audited: the private test receipt (`status: scored`,
  format `EXP063-mock-v4`, 2,422 test rows per arm). The
  validation receipt (`validation_only`) is correctly rejected
  by the auditor: it is not a scored test receipt.

## Result

**Historical report of the original audit: PASS.** Every stored arm metric,
diagnostic metric, paired comparison, error-census partition,
round-trip rate and derivation-guard value recomputes exactly
from the per-row predictions. `root_disjoint` arm metrics are
not stored with per-row predictions, so only their structural
consistency (compound-only counts, support, round trips) was
checked; feasibility/inventory blocks are stored-only.

Recomputed headline (compound cohort, n=930; simplex 507;
derivation 985):

| Arm | Exact boundaries | Simplex false-split | Derivation split |
| --- | ---: | ---: | ---: |
| A0 | 43.76% | 8.68% | 37.36% |
| A5 | 44.52% | 8.88% | 39.49% |
| A6 | 45.81% | 9.07% | 40.20% |

- A5 vs A0: **+0.75 pp** (95% bootstrap CI [0.00, +1.61] pp),
  11 gains / 4 losses / 915 ties. The interval includes zero,
  so the cumulative promotion criterion still fails.
- Simplex false-split guard: A5 rises +0.20 pp over A0, within
  the 1 pp guard. Derivation guard: A5 +2.13 pp over A0, below
  the 5 pp alert threshold (no alerts).
- Round-trip rate 100% for every arm.

These values agree with RESULTS_063.md. Defaults remain
unchanged; EXP063 receipts are never promotion-eligible.

## Limits

- A successful replay establishes internal consistency for checked fields.
  It cannot establish the producing code, permission or authenticity of the
  original inputs. The error census is checked for nonnegative counts and
  total failures. Its category assignments require independent lexicon
  evidence. The root diagnostic retained the original training lexicon
  and cannot establish unseen-root transfer.
- The integrated checker also validates row identity across the diagnostic
  and primary arms, ranked boundary evidence and threshold counts. Only
  fictional fixtures exercised these changes. The historical private
  receipt was not replayed for this integration. The summary omits
  free-form group labels and copies no unvalidated diagnostic subtree.
- EXP063 remains on hold. No new evaluation is authorized here.
