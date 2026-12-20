# CHAREVID002 — Indexed character evidence

Original preregistration. Later measurements are recorded separately.

Run `python experiments/indexed_char_evidence/verify.py` from the repository
root for local verification. This includes the separation checks, validates
module origins and reports per-seed test counts. It runs no timings.

Independent of WORD010–012 and EXP062. No production default changes.

Compare existing CompiledCharEvidence.cosines against an opt-in postings index over its existing immutable TRAIN grams. Preserve original document order, sorted gram summation via math.fsum, unseen query norm contributions, zero scores and exact profile identity. No labels or private source data.

Freeze implementation and fixtures before timing. Use deterministic fictional sparse, dense, disjoint and Unicode/technical-case corpora. Test exact tuple equality, empty queries, unseen grams, cross-profile rejection, repeated consumers and bounded index construction. Expose prepared comparison scores and matching document IDs without exposing source text in repr or pickle. Do not claim semantic accuracy improvement.

Benchmark on two CPU cores, interleave baseline/indexed timings, report construction cost, query cost, repeated-consumer cost, memory and negative results. Report sparse and dense separately; no adaptive threshold tuning on test. Preserve raw receipts and source identities. No hosted heavy CI. Do not merge before native tests and review.
