# Morphology family partition (proposal, no gold score)

Before C7/C8 evaluation, use `experiments.morphology_partition.propose_family_partition`
with the source-owner-approved original bytes and **an explicitly reviewed prior
exposure inventory**. Until that gate is met, exercise fictional inputs only
for qualification. Separately approved source-development diagnostics may
use a documented partial prior-exposure inventory; their reserved arm remains
unscored and cannot qualify an independent holdout.
The planner shares the source layout and normalized connected-family calculation
with `morphology_source_preflight`; it does not download data or produce an
acquisition or qualification receipt.

- Before observing predictions, select and record a seed and intended heldout
  percentage (integer 1–99). Assign whole connected families by a deterministic
  hash threshold; this is a family fraction, not a guaranteed row fraction.
- Any component touching a supplied prior-exposure word is excluded. The
  supplemental derivations contribute grouping edges only, not additional gold.
  The private membership lookup returns `None` for words outside the observed
  graph. A nonmatch or empty exposure list is not proof of independence.
- The aggregate report binds exact input SHA-256 pins, normalized exposure
  digest, split parameters and all family assignments; it records unmatched
  exposure, physical/unique row counts and empty arms. It never asserts that
  a holdout is verified. Keep membership and input lists outside Git.
- The partition is **not the gold cohort**. Next independently review exact
  source/permission/receipt, prior research exposures, feature mapping, ambiguous
  and unsupported rows, distinct-lexeme pairs, and the final candidate/lexicon
  configuration. Do not construct the inference lexicon from heldout answers.
  A supplied independent citation-form lexicon must have no heldout form→base
  mappings; report known-base coverage separately. Confirmatory C7/C8 scores and the paired compound split guard remain
  unqualified until those independent gates are met.

Verification: `python -B -m unittest experiments.test_morphology_source_preflight
experiments.test_morphology_partition` from the checkout (single command line).
Fictional regression controls cover exposure bridges, duplicates, empty arms,
canonical normalization, exact source pins and deterministic assignment.
