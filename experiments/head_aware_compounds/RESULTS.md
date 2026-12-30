# Head-aware compound abstention — #191 development results

The producer was frozen in PR #192 at
`f9d0b31a9120b199a94acd6cd3caed819b24ee71` before the run.
The exact #189 development selection and full historical comparator
reproduced. All five arms ran on two CPU cores; no training or inference
on any consumed validation/heldout or editorial gold cohort.

| Candidate | Exact positives / 1,108 | False compound splits / 567 | Derivation splits / 1,245 | Development gate |
|---|---:|---:|---:|---|
| Previous guarded conservative (3 parts) | 381 | 29 | 33 | Comparator |
| Guarded two-part | **413** | **27** | **32** | **Selected** |
| Head-aware three-part | 474 | 33 | 58 | Failed |
| Head-aware two-part | 519 | 31 | 57 | Failed |
| Head-aware cautious edits | 416 | 15 | 40 | Failed |

Two-part recognition makes a Pareto improvement: +32 exact positives
(+2.89 percentage points), -2 labeled false splits, -1 derivation split.
All five share the same morphology analyzer, which retains 596 exact
derivation analyses / 1,245; no standalone morphological accuracy gain is
claimed. The head-aware suffix exception improves positive recognition but
violates the predeclared derivation safety bound in every variant. Do not
adopt it by trading safety for recall. The first four columns represent
development data only; the maximum-two restriction could harm genuinely
long compounds. A fresh, independently authored boundary reference and
distinct-lexeme controls are required before promotion. No production
defaults change.

## Verification and retention

- Receipt: [development.aggregate.json](development.aggregate.json),
  SHA-256 `902ca3e09b087986422aaf40a6a6c3d0d0f05506d8124a1a13ed95b6e1fd02b1`.
- Local run: `PYTHONPATH=src:. taskset -c 0,1 python -B -m experiments.head_aware_compounds.development --private-dir [authorized-external-originals] --producer-commit f9d0b31a9120b199a94acd6cd3caed819b24ee71 --output [new-external-receipt]`.
  Exit 0; exact original receipt and previous development commitment checked.
- `PYTHONPATH=src:. taskset -c 0,1 python -B -m experiments.head_aware_compounds.verify`
  verifies the aggregate paired arithmetic, unchanged complete historical
  comparator and frozen candidate selection; this is not a second gold rescore.
- 894 unit tests run locally in 29.772 s, exit 0. Explicitly excluded three
  optional Torch-dependent modules (`test_components.py`,
  `test_legacy_algorithms.py`, `test_neural.py`) because Torch was not available.
  This is the complete locally runnable tests/ suite, not a claim that every
  historical experiment or optional neural test was rerun.
- CoDeRooMor and SweWiC originals were temporarily restored against exact
  earlier original-byte receipts for exposure reconstruction only and removed
  after the run. No raw publisher rows, predictions, private paths, or weights
  in Git. Original approved private development data and aggregate receipts
  retain their previous storage policy. No hosted Actions.

Disposition: complete the development-only issue, retain the failed variants,
and stop this series until fresh independent evaluation is available.
