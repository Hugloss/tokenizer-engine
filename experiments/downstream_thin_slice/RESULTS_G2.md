# G2 — Downstream thin slice (fixture-scale)

Run 2026-12-27 under `PROTOCOL_G2.md`. Authored fixtures only;
not real Swedish gold. Head-category task on novel modifier×head
combinations (10 held-out surfaces).

| Arm | Accuracy on covered | Coverage | Correct |
| --- | ---: | ---: | ---: |
| Whole-word baseline | — (no coverage) | 0.000 | 0 / 10 |
| Contract spans (`decide_contract`) | 1.000 | 1.000 | 10 / 10 |

Reading: segmentation through contract spans recovers the head
for every novel combination, while exact-surface lookup covers
nothing unseen. This demonstrates the *mechanism* (split →
head → category) at fixture scale; it does not show real
Swedish downstream gains, where segmentation itself is
imperfect (EXP063 exact boundaries 43.8%). No model promoted.
