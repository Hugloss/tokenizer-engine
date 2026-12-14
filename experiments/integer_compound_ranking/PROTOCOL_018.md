# EXP018 — A new, versioned integer-additive compound ranking model

**Preregistered before implementation and timing on 2026-12-14.** Base `ee13dfc218fde59b86e21e3c378e257c444c2294`. This is a task-neutral alternative score **model** using the lexical candidates already supported by `CompoundTokenizer`, not a silent correction of EXP008–017 results, an exact real-log-probability ranking, natural-language data, or a trained tokenizer.

## Problem and hypothesis

The historical `CompoundTokenizer.analyze(word, top_k=k)` performs floating-point additions/subtractions while using a per-state k-beam. On tied or near-tied, repetitive inputs, a 44-character authored word with lexemes `aaaaa:15`, `aaaaaa:16`, max_parts 8 can return different top-ranked results for independently called k=2 and k=16. The exact additive DP proof assumes prefix scores compose in a mathematically order-preserving way; floating-point accumulation may violate it. EXP016 snapshots pin one full-width result but do not repair the ranking mathematical contract.

### New objective (explicit and testable)

Define `Q(f) = round(10**12 * log(1 + f))` as a fixed integer weight for each lexical entry, and quantize configured split/linker/edit/whole bonuses to the same units once. Rank a path by the **exact Python integer sum** of all contributing weights and penalties, then by part count and the original lexical path tie key. This is **exact for the quantized objective** only (up to 0.5 units per quantized term); it may disagree with the historical float ranking and cannot claim exact ranking under the real transcendental logarithm.

## New independent API

- `StableCompoundRanker(splitter, digits=12)` compiles the lexicon entry integer costs **once** and exposes their derivation via an immutable `ScoringProfile` plus public `compile_word(word, max_edges=...)`, returning a reusable `CompiledCompoundLattice` with immutable edge candidates, source word/UTF-8 offsets and input fingerprint.
- `rank_compiled(lattice, top_k=...)` returns immutable `IntegerRankedCompound` objects with explicit integer score and corresponding reversible `CompoundAnalysis`; `decide_compiled(lattice, top_k=...)` gives a `CompoundDecision` compatible with existing `route_decision`.
- One scan to compile matching edges, and **no re-scan of lexical dictionary** for different k values on that compiled lattice. Guard stale/wrong-ranker lattice fingerprints, invalid Unicode, empty forms, oversized words, edge explosion, malformed k and budgets. No global mutable cache.
- New standalone module `tokenizer_engine.compound_integer_ranking`. Do **not** change `CompoundTokenizer` itself or replace its public scoring/ranking behavior, nor modify historical data, scores, receipts, or CPP/neural APIs.

## Frozen tests and measurements

- Compare top-1/2/3/8/16 analyses for stable prefix across the same compiled word and independently compiled words; verify all Unicode codepoints and original UTF-8 bytes reconstruct precisely.
- Independent exhaustive oracle for *small* combinatorial words including 44 repeated 'a' target (finite tiny dictionary), direct compounds/linking `-s`, final-`e` deletion, lexical whole-vs-compound collisions, empty/unknown, NUL/emoji/accents and forged wrong-lattice or invalid input.
- Compare versioned integer results to original float on frozen 313 synthetic forms; preserve **all** mismatches, including ties and changed scores, rather than treating differences as automatic improvements. Test a huge/failure budget rejection.
- Two CPU-affinity cores, nine paired timing rounds, old float `analyze(k=16)` versus stable integer ranker `compile+rank(k=16)`. Report cold compilation separately; optional reuse of lattice across k and multiple consumers. No regression/no speedup claims without measured values.
- Preserve negative/failed attempts and audited source SHA; avoid hosted Actions and model fits. If exact GitHub checkout is not runnable locally, explicitly distinguish exact new-file source and manually reconstructed preexisting dependency.

## Stop / promotion gates

A stable *quantized* score lattice is a useful exact combinatorial primitive but does not prove better Swedish morphology F1, semantic correctness, token count, causal LM likelihood or production throughput. Only independently annotated/rights-cleared Swedish and matched models could justify promotion. Real data gates: data-index #446, data-acquisition #562.
