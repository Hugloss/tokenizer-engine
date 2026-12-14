# EXP028 amendment 02 — Export complete reusable decision evidence without an extra lexical source scan

**Frozen before implementation; this is a public API correctness sub-study, not a second tuned performance benchmark.** The three raw original three-arm benchmark receipts remain unchanged and show the original adaptive scheme failing the mixed-workload guard. No new default promotion is requested.

## Motivation and scope

The adaptive analyzer already returns immutable AdaptiveAnalysisEvidence through analyze_with_evidence, but a caller who separately wants a complete conservative CompoundDecision or compiled route snapshot would otherwise call decide or prepare_compound and **rescan the same source word**. This is avoidable because the full-width ranked alternatives and their source-work metadata already exist.

Add a **separate standard-library-only module** with prepare_adaptive_compound(tokenizer, word) returning PreparedAdaptiveCompound. It must call tokenizer.analyze_with_evidence(word, top_k=16) exactly once, then construct the original conservative CompoundDecision, byte-exact word SHA-256, and the existing public CompoundSnapshot solely from retained analyses and immutable tokenizer metadata. Do not modify the measured adaptive_compounds.py implementation or the original compound_snapshot/compound_routing modules.

The returned object exposes the original frozen full-width alternatives, decision and existing decision_top_k/analysis_top_k consumers, plus its AdaptiveAnalysisEvidence (chosen strategy, source_edge_count, scanned_positions, threshold). No global cache, model import, hidden source read, secondary trie scan, or BPE/Unigram classifier dependency is permitted. Preserve original collision abstention and known-word protection.

## Frozen correctness verification

- Instrument _edges and require **exactly len(word) calls to derive both strategy evidence and a complete decision**, including unknown, empty, Unicode, dense and known-word collision cases. The original source scan under prepare_compound and independent decide remain appropriate *parity oracles*, but not part of the measured new call.
- Verify complete dataclass equality of the prepared CompoundSnapshot and the original prepare_compound results, including exact scores, linked edits, UTF-8 bytes, hash and all 1/3/8/16 slices.
- Use compiled_route_depths and route_decision with an unchanged deterministic reversible codec to prove the public resulting snapshot works with downstream consumers without recomputing lexical evidence.
- Preserve pickling/immutability, wrong tokenizer type and invalid Unicode/error boundaries.
- Run two hash seeds on two CPU cores, and keep source identity/timing receipts from original EXP028 variants unchanged.

**No new latency speedup or model-quality claim.** The new public adapter prevents a second source scan *only for consumers who need both pieces of derived evidence*; the already available prepare_compound remains the supported simpler path when adaptive strategy metadata is not needed.
