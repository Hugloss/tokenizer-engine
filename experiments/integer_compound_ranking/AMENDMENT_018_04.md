# EXP018 amendment 04 — Reuse the complete stable ranking, not just lexical edges

**Post-hoc design extension frozen before implementation/timing.** Earlier EXP018 integer-score experiments establish that repeated k1/3/8 DP execution, **even on compiled lexical edges**, can be slower than legacy floating ranking: observed positive/negative repeated timings vary between runs. The automatic dense tie-key approach was rejected for common words and has been reverted. Preserve receipts 1–5 and their limitations.

**New, independent optimization question:** once a caller requests multiple depths for the same word, why run any DP more than once? The EXP016 snapshot already avoided repeated floating DP; EXP018 should expose the same capability for the *versioned mathematically stable integer score*.

New API, without altering existing results:
- `StableCompoundRanker.prepare(word)` computes the lexical edge lattice **once**, evaluates the full top-16 integer DP **once**, and returns a frozen `IntegerCompoundSnapshot` containing original `lattice`, all `ranked` integer score/analyses and complete safe `CompoundDecision`.
- `.rank_top_k(k)` and `.decision_top_k(k)` return exact prefixes of the **same** ranking, without any further edge or DP scans and without dropping conservative lexical ambiguity/known-word protection. Return compatible `CompoundDecision` for existing `route_decision()`.
- `StableCompoundRanker.decide_compiled()` retains its convenience behavior, using a common private decision-construction routine to avoid divergence in safe/abstention semantics. No changes to historical `CompoundTokenizer` or numerical ranking objectives.
- Preserve 44-character exact quantized exhaustive oracle, all 313 synthetic forms, UTF-8/emoji/NUL, record source identity, and assert one analysis/DP invocation per prepared word (instrument via monkeypatch or count of `rank_compiled` calls).
- **Nine paired two-core timing rounds**, compare legacy `decide(word,k=1,3,8)` ×3, new `prepare(word)+slice(k=1,3,8)` once per word, and separate already-compiled lattice case. Report cold vs reused work and all negative cases, no real Swedish/causal LM claim. Threshold selection and B dense performance claims remain isolated research attempts, not production switches.

This is a new post-hoc measured component opportunity, not an implicit re-interpretation of prior experiments.
