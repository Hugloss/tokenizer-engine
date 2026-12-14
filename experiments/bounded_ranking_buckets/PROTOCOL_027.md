# EXP027 — Bounded stable insertion instead of repeatedly sorting DP buckets

**Frozen before running any EXP027 timing.** Parent commit `39767b5cb24be22bf0c4b0438ef42d885e1c68d0` (EXP026 merged). This is an independent, task-neutral optimization of the existing standard-library compound lattice. WSD006 PR #37 and historical benchmark implementations and results are out of scope.

## Specific performance problem

`CompoundTokenizer.analyze` currently does `bucket.append(candidate); bucket.sort(key=self._key); del bucket[top_k:]` **for each path extension**, often sorting up to 17 paths after the bucket is already full. The same candidate scores and path tie keys can be kept in ranked order, with only a bounded `bisect_right` insertion.

The candidate must:
1. Preserve original `_key` tuple order exactly (negative binary64 score, path count, lexeme/linker/edit structural path).
2. Preserve stable insertion **after** equal-ranking keys. When a full k-bucket gets an equal or worse candidate, discard it exactly as the original stable sort+trim did.
3. Preserve original binary64 score additions/subtractions, outgoing trie source scan, finite beam widths, unknown fallback, list of public analyses, known-word collision checks, Unicode offsets, and all documented API calls. Do not silently substitute the rejected EXP026 eager log cache.
4. Materialize and keep sorting keys only while the beam is live; do not build any cross-word hidden/global cache. Public source evidence remains available separately through `CompiledLexicalSource`.

## Frozen benchmark and controls

Reuse EXP026's **identical deterministic fixture constructor** and its source-frozen five workloads:
`sparse_decide`, `dense_decide`, `unicode_analyze`, `unknown_decide`, `cold_construct`.
The original fixture SHA-256 must remain `7889e5e78032c8f28c21a4e8cdc50f50707eb94544641cde44c3830f7e21c5e8`.

- Read unaltered original `compounds.py` from `git show 39767b5:src/tokenizer_engine/compounds.py` in an exact checkout. No hand-maintained or reconstructed baseline.
- Independently compare every public `analyze` and `decide` result for k=1,3,8,16 across every distinct fixture word, using complete dataclass serialization and **bit-identical float equality**. The baseline numerical scoring and representation order cannot change. Require 1,096 exact-parity comparisons.
- Additional focused tests cover equal ranking keys, high-ambiguity repeated surfaces, known-word protection, whole-word fallback, malformed inputs and callback-compatible compound routing.
- Benchmark on exactly 2 allowed CPU affinity cores with `PYTHONHASHSEED=0`; 9 alternated paired baseline/new rounds per five workloads (90 individual original samples). Same operation counts as EXP026: dense 4 repetitions, cold constructor 4, others 10. Standard-library only, no pretrained models.
- Preserve all 45 baseline-vs-candidate pairs and failed attempts. A synthetic component win requires >1.05× on the **dense** cohort and full parity. Treat a >3% slowdown on sparse or unknown as a failed deployment tradeoff even if dense improves. Constructor overhead and any negative case must be reported.
- Run two hash seeds for public regression tests and independent receipt auditor, reconcile source hashes, update component benchmark ledger and research review before merge. Temporary hosted CI only; remove workflows after qualification.

## Interpretation

This tests **Python lexical DP runtime**, not tokenizer training, BPE/Unigram accuracy, loss of a causal LM, real Swedish sense disambiguation or production vLLM throughput. A faster exact sort is algorithmic engineering only.
