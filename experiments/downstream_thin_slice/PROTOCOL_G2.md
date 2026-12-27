# G2 — Downstream thin slice: compounds → contract spans → one task

**Frozen 2026-12-27, before measurement.** Authored fixtures
only; not real Swedish gold.

## Task

Predict the semantic category of a Swedish-style compound from
its head (rightmost constituent): `place`, `object`, or
`person`. Gold category is the head's category by construction.
Compounds are modifier + optional `-s-` linker + head, built
from a frozen stem inventory; test compounds are surface-
disjoint novel combinations of seen constituents.

## Arms (same split, same lexicon)

- **Whole-word baseline**: exact-surface category map built
  from training compounds only; abstains on unseen surfaces.
- **Contract spans**: `CompoundTokenizer.decide_contract` on
  the caller lexicon of constituent stems; the category is
  read from the last annotation label of the suggested
  hypothesis. Abstains when the decision abstains or the head
  has no category.

## Done when

Receipt with accuracy and coverage for both arms on the
held-out combos, helps/no-effect/hurts reported. Positive or
negative, this closes the "no measured downstream effect"
gap at fixture scale. No real-data claim.
