# Known frozen-evidence drifts

Recorded 2026-12-27. Six studies fail the development profile
on pristine `origin/main` too; these are frozen-evidence
audits refusing stale source pins, not regressions. Do not
re-pin frozen receipts to force a pass — that would rewrite
historical evidence.

| Study | Failure | Cause |
| --- | --- | --- |
| adaptive_pair_fusion | `source_sha256` mismatch: `src/tokenizer_engine/compounds.py` | `compounds.py` changed after the EXP057 freeze (policy fingerprinting, contract conformance) |
| exact_prefix_keys | measured source blob mismatch: `compounds.py` | Same drift (EXP046 evidence) |
| siamese_lexical_embeddings | `source_sha256` mismatch: `compounds.py` | Same drift |
| six_view_neural_fusion | `source_sha256` mismatch: `compounds.py` | Same drift |
| automatic_context_roles | prior checkpoint replay mismatch | EXP059 checkpoint reconstruction requires Python 3.12.16 / NumPy 2.3.5 (see README); current env is newer |
| factorized_context_roles | prior checkpoint replay mismatch | Same environment requirement |

Re-running these studies at their frozen source commits
(`tools/frozen_replay.py`) is the supported path; the
development profile on the working tree is expected to fail
until `compounds.py` is unchanged from each freeze.
