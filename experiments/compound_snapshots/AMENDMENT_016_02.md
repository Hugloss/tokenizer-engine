# EXP016 amendment 02 — Linear validation of component surfaces

This follows the **negative** amendment-01 result: deriving the shared codepoint→UTF-8 mapping through `encode_utf8` was logically equivalent but slowed the repeated-ranking test, reducing the baseline/snapshot median ratio from 1.6067× to 1.2034× in a new 9-round run. The separate pre- and post-run JSON receipts are retained locally and will not be overwritten.

Before additional code changes, freeze another optimization trial:
- Avoid building a global byte-offset tuple solely for already materialized lexical analyses. Instead, for each analysis independently stream its contiguous component surfaces once, validate `start/end` against original source codepoint slices and accumulate exact UTF-8 byte lengths of **each component**, comparing with stored byte start/end; reject all malformed pieces, booleans pretending to be integer offsets, missing coverage or Unicode-invalid surfaces.
- Preserve conservative choices and every original full-width hypothesis on all 313 authored forms, including unknowns/empty/Unicode and handcrafted invalid/forged analyses.
- Execute exact same 9 paired rounds under 2 CPU-affinity cores. Retain all measured medians and source hashes; if no improvement over the original `verify_round_trip` method, revert to the simpler version instead of claiming a speedup.
- Optional output must not change the root-package import or frozen morphology math. No LM/source-generalization claim.

The original protocol and earlier failed optimization remain archival evidence, never retroactively refrozen.
