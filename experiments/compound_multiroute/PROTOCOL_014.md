# EXP014 — Bounded multi-analysis compound routing, exact decoding, reuse

**Status: preregistered before implementation or model fitting.** Optional task-neutral token routing atop `tokenizer_engine.compounds`, not a trained tokenizer, validated Swedish morphology, or causal LM. Do not select settings using held-out test results.

## Question and hypotheses

EXP011 found marker-free components did not beat a separately whole-word-trained reference. EXP012 (ongoing independent PR) found a small 7/198 synthetic BPE-512 improvement with hybrid training and one analysis; BPE-384 regressed. Can considering multiple **already available lexical hypotheses** reduce token count versus single-analysis routing, while keeping an ordinary token-ID-only decoder, protecting known-word collisions and making the expensive analysis reusable?

Hypothesis H1: bounded top-8 alternatives with cost-based selection may use fewer IDs than top-1 on ambiguous forms. H2: top-8 cannot increase per-model ID count versus top-1 or whole when the same model/decision/policy is used, by construction. H3: known-complete-word protection may discard potential savings, a visible quality/coverage tradeoff. This experiment makes **no** accuracy claim from these token-count inequalities.

## API scope and contracts

- New optional standard-library module with (a) function to route a precomputed `CompoundDecision` and (b) convenience word+splitter wrapper. Neither requires SentencePiece at import. Return inspectable immutable candidate records, exact stream, costs, encoding/decoding work counters and fallback reasons.
- One `CompoundTokenizer.decide(word, top_k=k)` per new word, not per candidate, and **zero additional analyzer calls** when routing a supplied decision; cache exactly identical candidate component strings within one route. No global mutable cache.
- Rank only the bounded lexically returned hypotheses; **never assert global minimum over all segmentations**, trained semantic confidence or false-split safety. Whole-form baseline included, always win ties. Do not alter the morphology algorithm or its historical scores/receipts.
- Decode selected streams with **one unmodified decoder** and no marker, segmentation sidecar or edits to original bytes. Reject shorter candidate ID sequences that fail exact UTF-8 round trip; preserve failure diagnostics. If the ordinary whole-word encoding fails byte-exact decoding, fail closed. Empty input and invalid ID streams must be explicit, not silently normalized.
- Default: protect recognized whole lexicon forms from forced splits (known-word ambiguity conservative); permit explicit opt-out only for sensitivity diagnostics. Thus the default may fail to recognize some known compounds.

## Frozen experiment / comparisons

- Author **new tests** with (i) top-ranked lexical analysis longer in ID count than a lower-ranked one, (ii) repeated surface pieces across analyses (cache), (iii) invalid concatenated decode, (iv) known-word collisions, (v) unicode+NUL/empty, (vi) deterministic ties, (vii) bad encoders and corpus-wide reconstruction.
- If feasible, reuse unchanged authored EXP008 split (122 train, 98 validation, 93 test), 37 synthetic lexemes and existing EXP011 **raw** training corpus only. BPE and Unigram with actual caps 384 and 512; use frozen EXP011 trainer flags, same 8-copy training text, and 2 CPU-affinity cores. Evaluate **whole**, **top-1**, **top-8**, protected and unprotected, with the *same* fitted model; no hybrid-training comparison (tracked by separate PR #13). Keep test wordforms unseen but admit shared lexemes. Do not alter/rebalance the frozen corpus.
- Primary evidence: paired token totals, gains/ties/losses versus whole and top-1 on the same fitted model; exact-decoding counts, rejected candidates, recognized words protected, encoder/decoder calls, actual vocab allocations and training provenance. Explicitly classify any no-gain outcomes. No latency or causal bits-per-byte claim unless separately preregistered and controlled.
- Preserve exact source/receipt hashes, results and negative cases; don't overwrite finished receipts. If source checkouts or models cannot be independently replayed, mark limitations without claiming verification.
- Keep this PR's paths separate from open EXP012 context, hybrid and EXP013 finite-state DP PRs. Avoid heavy hosted CI training.

## Stop / promotion gates

No promotion based on 93 synthetic held-out forms; require reviewed CoDeRooMor original rights and bytes and a lemma/root/source-disjoint real Swedish evaluation (blocked via data-index #446 and data-acquisition #562). Compare independent real text, simplex false splits, semantic outcomes, exact reconstruction, token counts, runtime and causal byte likelihood. Preserve negative results.
