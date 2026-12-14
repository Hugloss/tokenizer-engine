# WSD003 — Sense-aware lexical relations and reviewed surface expansion (frozen pre-implementation)

**Freeze date 2026-12-14.** No new WSD model fits, benchmark scores, or licensed dictionary data included. Task-neutral reusable library source, not a taxonomy or private corpus.

## Problem and hypothesis

Merged EXP012 distinguishes some uses of Swedish `bilade`; WSD001 stores external per-occurrence evidence, explicit abstention, original text hashes, and verified grammatical templates. WSD002 learns family weights on fictional numerical signals but fails its 15% desired error rate in held-out and distribution shift. The next missing piece is a **sense-addressable lexicon** separating *synonyms* from merely related/hypernym/derivational words, while never silently converting a lemma into a different surface form or triggering a substitution.

Hypothesis (engineering only): An immutable source-neutral lexicon with direct sense IDs, surface form lookup, explicit typed relations, provenance and reviewed inflected/syntax-constrained replacement templates prevents meaning leakage between homographs. Index reusable relations once per lexicon build, expose read-only indices and a source fingerprint to downstream consumers. This is not a claim that dictionary lookup resolves polysemy in context.

## Predeclared public contracts

New module `tokenizer_engine.sense_lexicon` (standard-library only), without changing existing source-hashed experiments:
- `SenseRecord(sense_id, lemma, pos, gloss, provenance)`, `SurfaceForm(surface, sense_id)`, `SenseRelation(source_id, target_id, kind, provenance)` with explicit `synonym`, `related`, `broader`, `narrower`, `derivational`, and `ReviewedExpansion(source_id, target_id, surface, replacement, required_after, provenance)`. The source and target sense IDs must exist. No external resources bundled.
- `SenseLexicon` builds deterministic immutable **exact surface** and **sense-relationship** indices once, with original forms and UTF-8 intact. Case folding is not automatic: proper-name `Tornet` must not collapse with common `tornet`. Public `source_sha256`, `lookup(surface, pos=None)`, `relations(sense_id, kind=None)`, `synonyms(sense_id)`, `approved_templates(sense_id, surface)`, and `inventory` let other modules reuse expensive derived lookup information.
- Only a **direct explicit `synonym` edge**, never a broader/related/derivational relation or transitive graph walk, can authorize an optional reviewed *surface-form template*. Validation rejects missing synonym relationships, duplicate IDs, duplicate contradictory definitions, malformed Unicode, nonsensical relation kinds, invalid empty surface or replacement, and mismatched senses. Entries retain source/provenance strings but code does not claim that they certify licences.
- `approved_templates` returns the existing `ExpansionTemplate` objects consumed by WSD001 `render_approved`, no automatic call to the renderer. The original source word and offset fingerprint remain owned by WSD001. The lexicon never rewrites text by itself or infers verb conjugation or lemma without an explicit reviewed form.
- Preserve multiple senses on identical surfaces. Unknown surfaces produce an empty candidate tuple; unknown explicit sense IDs fail closed. Only direct synonyms appear in `synonyms()`. No inferred equivalence by multi-step reachability.
- This module has no network access, model downloads, classifications, third-party corpus files or heavy dependencies. All example links are deliberately authored toy lexical records and are **not verified Swedish synonym truth**.

## Frozen diagnostic cases to test

1. `bilade` has **travel** and **demolition** sense entries; surface lookup must return both and refuse to decide without supplied context.
2. `bilade upp golvet och bilade ner till Europa`: externally routed two senses produce correct *optional* reviewed replacement, never doubled `upp`, with original string intact and correct codepoint/byte offsets.
3. `mus` must retain animal and computer-device meanings; `datormus` (device) never appears as animal synonym; `gnagare` is an explicit `broader` relation and cannot authorize a synonym rewrite.
4. `doktor` can denote physician or academic title. Only an explicit sense-specific link to `läkare` is a synonym; `forskare` as related is not automatically equivalent.
5. `Tornet` proper noun and `tornet` common form must not collapse in default lookup.
6. Two consecutive synonym edges A↔B↔C must not manufacture A↔C.
7. `plockning` and `plocka` with derivational relation must not be conflated by lemmatization.
8. Unknown senses, malformed UTF-8, dangling links, wrong sense/source, mismatched expansions and duplicate definitions fail closed.
9. Exact surface/inflected form match and required-following-word guards remain necessary; a reviewed relation alone is insufficient to rewrite.
10. Deterministic lexicon fingerprint, order-independent read-only indexes and strict original text reconstruction.
11. Collision/conflict cases with two different approved replacement forms: let WSD001 renderer preserve original and report `conflicting_templates`.

## Verification and admission

Use exact two CPU cores, local standard-library tests. The only benchmarkable optimization in scope is derivation reuse: build relation/form lookup indices once per lexicon; no performance speedup claimed without matched timing. Preserve negative results and failed cases. Do not edit frozen EXP012, WSD001 or WSD002 receipt/data/model source; don't touch ongoing compound hybrid PR #13 or quality PR #19. Open as review-ready PR, then merge only after independent tests and source-integrity checks. A real licensed Swedish lexical graph and context/lemma/source-disjoint sense benchmark belong to a **separate preregistered** experiment, not this engineering study.
