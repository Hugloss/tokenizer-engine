# EXP012 grammar-safe paraphrase amendment — before first scoring

**The original fixture and its case labels remain frozen.** Its `EXPANSIONS`
values are useful meaning glosses but cannot all be substituted literally into
the target verb span. Specifically, `bilade` -> `bröt upp` in `bilade upp`
would yield `bröt upp upp`.

For this scoped synthetic benchmark, the proposed evidence resolver will keep
`travel` -> `körde bil` and substitute `demolition` -> `mejslade` into the
**verb form** `bilade`, preserving already present particles (`upp`, `bort`,
`sönder`). This is one author's inflected construction-compatible paraphrase,
not a claimed universal Swedish synonym or a learned inflection algorithm.

Grammar-safe synonym generation remains an open problem; future evaluation
should separately score semantic fidelity and fluency with independent human
judgments. This amendment was recorded before running any held-out scoring.
