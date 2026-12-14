# EXP010 amendment 01 — explicit fixed-hash assignment seed discrepancy

**Recorded after the first fictional benchmark and before PR merge (2026-12-14).** This is an evidence/qualification correction, not a retroactive change to the original preregistered protocol. Preserve [PROTOCOL_010.md](PROTOCOL_010.md), immutable original source commit `d3b2c58fd99f10836048084ccea15b538f06bbf4`, and the entire raw compressed receipt.

## Exact discrepancy

The preregistered protocol says to fix **numeric component-assignment seed 1010**. The pre-run implementation instead uses a hard-coded *versioned* SHA-256 salt `EXP010-connected-root-v1|` with no numeric 1010 included in the hash input. The deterministic hash is otherwise fixed before metrics, with thresholds 65%/15%/20% and no post-result tuning. The paired bootstrap uses its preregistered numerical seed **1011** correctly.

Thus the reported zero-exclusion structural graph theorem, original root-family connectivity and source/surface counts are **independent of this seed discrepancy**. But **specific hashed train/validation/test assignment counts** belong to the implemented salted hash, **not** to the literal 1010 preregistration. They are descriptive exploratory results rather than a fully preregistered partition realization; no actual Swedish corpus was involved.

## Decision and preservation

- **Do not relabel or overwrite** the 8,353-byte original receipt, immutable source SHA or these observed counts to claim perfect adherence.
- **Do not promote** EXP010 hashed cohort qualification or use it to replace EXP008's frozen primary holdout.
- The graph theorem and paired cluster-bootstrap comparison retain their mathematical/synthetic meaning, provided this precise deviation is stated.
- A later corrected numerical-seed partition would require a separately frozen source/receipt and must be compared as a *different assignment realization*, never a silent rewrite.
- All existing negative results (single giant graph, only 12 test simplex controls in separated fixture, no qualified overall cohort, CI direction changing under the control) remain intact.

**Scientific level:** EXP010 establishes a tested reusable **diagnostic**, not a fully preregistered *cohort assignment comparison*, a real-language tokenizer benchmark, a measured speedup or a better model.
