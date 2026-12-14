# WSD001 — Safe contextual expansion router (pre-implementation protocol)

**Status at freeze:** engineering protocol only, before source and tests; no new model training, no accuracy or speedup claim.

## Why this exists
Merged EXP012 distinguishes Swedish `bilade` senses per occurrence but exposes an illustrative `render_expansions()` that uses `decision.paraphrase` automatically. Selecting a sense does **not** justify a grammatical rewrite, a verified synonym, or replacement on a mutated sentence. EXP012's source-hashed receipt must remain immutable. WSD001 therefore adds a **separate versioned, task-neutral module** and tests, without modifying `sense_fusion.py`, its archived receipt, or existing experiments.

## Predeclared public contracts
- Analyze the input sentence once into original Unicode word spans, with an immutable fingerprint of the original UTF-8 bytes. Expose both character and UTF-8 byte offsets, with no case folding or normalization of the source.
- Accept independent `EvidenceSignal(sense_id, provider, family, strength, detail)` records from a caller. Group correlated votes by `family`; at most one (strongest) weight per family/sense contributes. Unknown senses, malformed weights, duplicate/empty identifiers fail closed. Keep all raw evidence and provenance. Reuse the merged EXP012 `resolve_sense` with family names as independent source labels. Multiple providers from the same family never satisfy `min_sources=2`.
- Return a source-bound per-occurrence `RoutedDecision`; leave all alternative sense scores visible, select or abstain. No pretrained NLP is claimed.
- Select an **optional independently approved** `ExpansionTemplate(sense_id, surface, replacement, required_after)` after a sense choice. Template must match the exact verb surface; `required_after` consists of literal consecutive word forms after the verb. If there is no template, or multiple applicable templates demand different replacements, decline to rewrite. Never use free-form lemma guessing or automatically replace all occurrences of the same word.
- Before rendering, verify immutable source fingerprint, exact original spans, non-overlap, unique mentions, and selection/template sense correspondence. Return original text *and* derived text separately, with inspectable reasons and old/new offsets. All rewritten spans use string slicing, never global replace.
- Keep the entire system standard-library-only. No third-party corpora, model downloads, licensing assumptions or classification taxonomy logic.

## Frozen diagnostic cases to verify
1. `Jag bilade upp golvet och bilade ner till Europa.` must allow distinct interpretations with `mejslade upp` and `körde bil ner`, and no doubled particle.
2. `Jag bilade upp.` with no evidence remains unchanged.
3. `Vi bilade genom Tyskland.` with **external caller evidence** may be interpreted as travel, but without an approved `genom`-compatible template must remain unchanged.
4. Evidence from two providers sharing `lexical` family must not satisfy a two-family threshold.
5. Contradictory families with insufficient margin abstain; unknown senses reject.
6. Reusing the decision after changing *surrounding context* (even with identical mention offsets) must refuse to render.
7. Unicode `Åsa`, NUL, emoji and distinct codepoint-vs-byte offsets must be validated.
8. Overlap, repeated decisions, invalid templates, conflicting templates and stale words fail closed without modifying originals.
9. Read sentence word spans only once when routing multiple target occurrences, and keep intermediate evidence publicly accessible.
10. Importing the root package must remain free of optional dependencies.

## Verification/evidence
No new scored Swedish benchmark: controls are deterministic API tests, not new model fits. Run focused tests on exactly two CPU cores. Retain all failures and audit that the existing source-hashed EXP012 receipt still verifies. Other open PRs (#13 hybrid compounds, #15 compound routing) must remain untouched. Merge only after local verification and GitHub head check. Optional future training, calibration, synonym quality and corpus/rights acquisition belong to a separate preregistered study.
