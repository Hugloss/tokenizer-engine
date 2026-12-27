# E2 — Misspelling correction with false-correction guard

Run 2026-12-27 under `PROTOCOL_E2.md` on frozen authored
fixtures (EXP051 vocabulary). Guard: correct only on unique
normalized-exact or unique reviewed-alias evidence; heuristic
candidates abstain; identifier spans never touched.

| Metric | Value |
| --- | ---: |
| Correction accuracy (correctable, n=5) | 1.000 |
| False-correction rate (correct text, n=26) | 0.000 |
| Heuristic abstention rate (n=5) | 1.000 |
| Identifier preservation (n=7 spans) | 1.000 |

Reading: the guard is safe by construction on these fixtures —
it can only correct what a unique trusted form licenses, so
homophone collisions and heuristic-only variants are preserved.
Recall is deliberately low: heuristic-only misspellings
(Öhrnar, hvem, wagn) are never corrected. Real-Swedish
accuracy and false-correction rates remain unmeasured; this
receipt closes the fixture DoD only.
