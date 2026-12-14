# EXP015 — Reusing compiled byte-vocabulary matching across exact string lattices

**Frozen before implementation, correctness runs, or timing.** Source owner: `tokenizer-engine`; this proposal adds a task-neutral standard-library utility and an experiment adapter, without modifying frozen EXP013 files or the open sense/compound-routing PRs #12/#13/#15. Baseline: merged main `8939fdc7c18b40282f845ec08c9ac6dda0178018`.

## Question and hypotheses

EXP013's `compile_byte_lattice(text, vocabulary)` tests every vocabulary piece against every target byte offset. Its returned lattice and finite-state DP are already reusable across state models, but the **vocabulary lookup structure is rebuilt as an implicit full scan for every word**. H1: a **public, immutable compiled prefix matcher** built once per vocabulary reduces median *per-word lattice construction time* on moderate/large vocabularies without changing any token matching edges, exact path counts or finite-state likelihoods. H2: small vocabulary workloads may regress due to index construction or trie traversal; preserve such regressions. H3: compilation cost may eliminate wins on one-shot tiny workloads; report the index build cost and an amortized break-even in number of words, not only repeated-lookup median.

No generative-model quality, language understanding, tokenizer compression or model-training speedup is predicted. This is a reusable computational component comparison, not a new tokenization model.

## Proposed API and ownership

Add `tokenizer_engine.byte_matching.compile_byte_matcher(vocabulary, ...)` producing an immutable, public `CompiledByteMatcher`, with inspectable sorted token IDs, exact original byte pieces, trie transitions and terminal token-index IDs. Then `matcher.match_lattice(text, max_bytes=1024, max_edges=200000)` returns a public immutable graph carrying *all* outgoing edges in original sorted-ID order, exact path count and edge count. No automatic globally hidden persistent cache; callers explicitly compile/reuse one matcher.

A separate `experiments/compiled_byte_matching/` adapter may convert that graph into the frozen `experiments/finite_state_byte_dp/forward.ByteMatchLattice` to test exact end-to-end finite-state probabilities. Do not edit the immutable EXP011/013 original baseline, code, result or audit receipts. Public package root import stays standard-library-only; no classification-engine or PyTorch import.

Independent validation: nonempty bytes only, strict integer token IDs (reject bool), duplicate byte pieces under distinct IDs preserved, non-UTF8-aligned token pieces permitted as bytes, UTF-8 input exact including `å ä ö`, NUL and emoji, reject lone surrogates, deterministic edge ordering and exact path counts, bounded node/total-byte/target/edge resources, no hidden mutable trie caches.

## Frozen fixtures before running benchmarks

Use **fictional** deterministic random vocabulary and target generators, never source corpus data. Seed `15015`, requested vocabulary sizes **8, 256, 2,048 and 8,192** with single-byte fallback where needed. Each size generates **64 independent target strings** of 24–72 UTF-8 bytes from a Swedish/ASCII/codepoint alphabet, with shared prefixes, 1–4 byte subpieces and repeated strings where possible. Exact target and generated vocabulary identities must be hashed and recorded. If the generator cannot meet the requested unique token-ID count or target limits, mark that arm infeasible, do not silently reduce size.

Run correctness before any timing: edge-by-edge equality and path count against frozen EXP013 enumerative `compile_byte_lattice` for all 256 size×text pairs; test finite-state scoring equality for a small representative independent subset. Include a separate independent brute-force tiny token-path enumerator, UTF-8/NUL/emoji controls, duplicate-token ID controls, path-count exponentiation, resource-budget refusal and immutable API tests. Retain all negative and failed controls.

Timing after correctness: two local CPU affinity cores and one process with `PYTHONHASHSEED=0`, standard-library timing. Warm both APIs without reusing measured results. Execute **nine interleaved paired rounds**, each round re-running the exact same 64 inputs once per implementation. Alternate baseline-first vs matcher-first to reduce systematic order bias; disable GC only during timed segments. Independently time (a) matcher build once, (b) original full scan for the 64 words, (c) matcher reuse for the same 64 words; record each raw observation, no averaging away failures. Benchmark compilation-inclusive `index build + matching` as a separate one-shot cost. Do **not** make a speedup claim for the end-to-end finite-state model unless separately measured.

Measurements: median full-scan milliseconds/64 words, median reused-index milliseconds/64 words, matching speedup, index build milliseconds, simple break-even \(N\) using measured per-word differences, number of nodes/transitions, exact edges/path counts and hardware/timing limits. **If new matching is slower or equal, record an explicit neutral/negative result and avoid promotion.** The 8-piece arm is a required negative-cost control.

## Verification and release policy

Pin exact implementation commit **before** timing or comparing results. Run focused local tests and ideally existing package/EXP013 tests without hosted CI; record exact commands and pass/fail/skip counts. Save per-observation immutable receipts with fixture and source SHA-256, hash-seed, CPU affinity, Python version, benchmark rounds and whether checks are locally executed or only committed. Provide independent no-timing audit of original outcome arithmetic and corruption controls. A controlled speedup only earns a *component benchmark* claim, never a trained-tokenizer or generative-LM claim.

While PRs #12, #13 and #15 are open, do not modify their files or combine experimental results. Merge only after verification, scope review and conflict check.
