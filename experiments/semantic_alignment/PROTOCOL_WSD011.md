# WSD011 — Reviewed, source-bound sense alignment across texts

**Protocol frozen before implementation, based on main**
`46775b5af0be7d551ab3317ad92b7f60e72b4f9b`.
This is a new, optional task-neutral component. Do not edit in-progress
parallel PRs #75 (compound root splits) or #76 (anchored cue prediction).

## Research question

Given two independently routed and explicitly selected **word senses** and
a source-reviewed WSD003 lexicon, can a consumer distinguish:
1. Same exact sense / directly reviewed synonyms (equivalent for this
   narrowly declared lexical relation).
2. Different senses of the **same reviewed lemma**.
3. Related or broader/narrower/derivational words which are NOT established
   interchangeable synonyms.
4. Unknown/inadequately evidenced comparison, requiring abstention.

Without this distinction, a classifying consumer could incorrectly treat
`doktor` academic and physician senses as interchangeable with
`läkare`, infer `gnagare` as a direct synonym of `mus`, or
transitively close synonym links A->B->C.

## Contract

- Existing `ContextDocument` and `RoutedDecision` bind original exact
  per-occurrence spans and SHA identities. Stale/forged positions fail.
- Existing `SenseLexicon` must attest the exact original surface and
  selected sense; casefold, stemming, learned similarity or inferred
  normalization are forbidden.
- Direct `synonym` edge in either reviewed direction is sufficient for
  candidate equivalence; do not infer multi-hop closure.
- Same exact sense ID (both attested) is equivalent by identity.
- Same lemma with two explicitly distinct attested sense IDs is
  `different`, even if the surface spelling is identical.
- A directly declared related/broader/narrower/derivational edge is
  `related_not_equivalent`, **not** a safe synonym expansion.
- No direct evidence between distinct lexemes is `abstain`,
  **not** automatically a negative synonym label.
- Any selected-sense abstention or unknown lexicon attestation yields
  `abstain`; contradictory direct edges fail closed.
- Preserve immutable audit: both source hashes, original mentions and
  chosen sense IDs, lexicon fingerprint, direction, edge provenance and
  result reason. Do not rewrite or modify original text.
- No dictionary downloads, corpus copies, new model weights or confidence
  probabilities in the package root.

## Authored safety oracle

Use WSD003 toy lexicon only as first-party diagnostic:
`mus.device` vs `datormus.device` -> direct synonym;
`mus.animal` vs `gnagare.animal` -> broader relation, never synonym;
`doktor.physician` vs `läkare.physician` -> reviewed direct synonym;
`doktor.academic` vs `forskare.academic` -> related only;
`bila.travel` vs `bila.demolition` -> different reviewed same-lemma
senses; A->B->C toy chain A vs C abstains; same sense selected in
two original texts equivalent; unknown/stale context abstains or rejects.

Acceptance: new focused tests pass and no authored safety-negative is
mistaken for a verified direct synonym. Preserve all test failures and
limitations. Test pass is NOT a heldout semantic accuracy score.

## Future qualification

Actual Swedish pairwise accuracy requires a new independently reviewed,
rights-cleared, lemma/source/expression-disjoint test; use SEM001 and
BENCH050 as public stress tests only. Prior SweWiC WSD006 538/999 and
542/999 measure a separate model task and must not be rewritten into new
synonym accuracy. Do not make any inference of learned metaphor/compound
generalization from this semantic contract.
