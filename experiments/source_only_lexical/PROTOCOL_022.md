# EXP022 — Compile lexical source without eager exact ranking

**Pre-implementation freeze (2026-12-14).** Base commit: `f5cbcd5d4b92e6bf17874c7c6255b0977aa77616` (includes merged EXP020 and the separate documentation PR). Concurrent EXP021 real-codec evaluation owns the other branch. EXP018 and EXP020 historical source, tests, receipts and benchmark definitions will not be edited.

## Research question

The EXP020 reference reuse path first calls `compile_stable_compound_rank(splitter, word, max_k=16)`. That call BOTH scans lexical edges and performs a full exact top-k dynamic program, even when the initial ranking is not used by consumers who will subsequently rerank the source under multiple policies. **H1:** a source-only immutable compiler can avoid that initial unused DP while retaining exact lexical edge order, log1p atomic score units, UTF-8 byte offsets, and downstream EXP020 ranking equivalence.

The source-only compiler will share immutable `StableCompoundEdge` and `CompiledStableCompoundRanking` public representations but will expose a **distinct typed source object**, never an externally incomplete ranked `CompiledStableCompoundRanking`. A separate narrow adapter permits reuse of EXP020's scorer without modifying historical implementation files. No global cache or extra source scan.

## Explicit nonconflicting API

New standard-library `tokenizer_engine.lexical_source` module:
- `CompiledLexicalSource`: frozen `word`, source edges, count and UTF-8 codepoint-to-byte offsets.
- `compile_compound_lexical_source(splitter, word, max_edges=50000)`: lexical scan exactly once per original input codepoint, exact same lexical ordering/validation/atomic score semantics as frozen EXP018; no ranking DP and no hidden lexical normalization.
- `rerank_lexical_source(source, policy, max_k=16, max_updates=1000000)`: reuse EXP020 ranked policy algorithm by constructing a **private** compatible view with an empty result, returning only a complete normal ranked result. Do not modify the source or EXPO20 scorer.
- Validation and limits: plain input types, strict UTF-8 including NUL and non-BMP, no surrogate normalization, exact byte offsets, finite positive lexical weights, edge budgets, source authenticity is caller responsibility.

Source-only compilation is opt-in. The original `compile_stable_compound_rank` stays frozen for EXP018 historical replay; the EXP020 API is unchanged. No promise of zero-copy Python-object memory accounting.

## Frozen correctness grid

- Exact old EXP018 `source_edges`, `source_edge_count`, `byte_offsets` equivalence for all 192 generated fictional words from arms `sparse_swedish_style`, `medium_ab`, `dense_ties` (64 per arm, seed 18018).
- For three EXP020 frozen score policies, compare all **576** source-only rerank output rankings/score units/DP updates with both frozen EXP020 reranking and fresh EXP018 exact compilation. Verify UTF-8 roundtrips. Small exhaustive oracle and max-parts/top-k variation also required.
- Count actual lexical source method calls: exactly `len(word)` on initial compile, zero on rerank. Malformed input, invalid Unicode scalar, mismatched source graph, over-budget graphs and caller-independent immutability must fail safely.
- Explicit empty-word and absent-dictionary fallback, linking `s`, `e` and edited suffixes, NUL/emoji/combining-character offsets, known-word ambiguity.
- Tests use both hash seeds 0 and 123, exactly two CPU cores where measurable. No claim of passing before a real run.

## Performance gate and attribution

Controlled **cold first three-policy use** comparison on the same frozen 3 × 64 authored words and policies:
A. EXP020 method: `compile_stable_compound_rank` (P0) once for each word then `rerank_compiled_lexical_lattice` P0,P1,P2.
B. EXP022 method: `compile_compound_lexical_source` once for each word then `rerank_lexical_source` P0,P1,P2.
Retain timing for the source build and policy reranks **separately**; both arms pay graph compilation. Run 9 alternating pairs per workload (CPU affinity exactly two, hash seed 0) and preserve all raw observations including regressions. Assert all output rankings match BEFORE timing, and compare lexical scans, DP update counts, original UTF-8 output and work count. No source mutation after benchmark source freeze. Measure peak memory if feasible; otherwise mark unmeasured.

Only report measured *component* cold-first-use speedups with explicit full cost. If no comparable two-core benchmark can execute, report capability and unqualified timing separately; do not estimate from frozen EXP020 receipts or claim a speedup. Maintain separate original receipt and checksum; never rewrite EXP018/020 evidence.

No trained model, gold Swedish annotations, LM BPB, natural lexical rights, language understanding, vLLM performance or production speed assertions. Publish a source-bound component ledger entry only if a benchmark actually completes.
