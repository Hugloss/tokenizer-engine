# Morphology relation schema (C6)

Schema for C7 (lemmatization/inflection) and C8 (derivation), and for
admitted relation data (B4). Schema: `src/tokenizer_engine/morphology.py`;
authored fixtures in `tests/test_morphology.py`.

Caller-lexicon analysis (C7/C8 mechanism controls, landed):
`src/tokenizer_engine/morphology_analysis.py`
(`MorphologyAnalyzer`), fixtures in
`tests/test_morphology_analysis.py`. It emits `MorphAnalysis` /
contract `lemma` annotations from a caller-supplied citation-form
lexicon using bounded noun/verb/adjective inflection and
derivation suffix inventories. A surface that is itself a lexicon
lemma retains its identity and any explicit paradigm alternatives, blocking
suffix guesses. Derivations
never assert meaning equivalence; forms with no exact stem match
abstain as `unknown`. No accuracy claim: definite `-en/-et` forms
record definiteness only (number is suffix-ambiguous), stem-vowel
changes (`bok`/`böcker`) abstain, and gold accuracy / held-out
false-merge gates still live in the open C7/C8 issues.

## Relation kinds

- `inflection` — form of the same lexeme (`husen` → `hus`), grammatical
  features required (number, definiteness, tense, …).
- `derivation` — new lexeme from a base (`tillverkning` →
  `tillverka`), derivational suffix recorded where known.
- `lemma_of` — analysed form to citation form (`sprang` → `springa`).
- `compound_constituent` — constituent of a compound; boundary and
  linker evidence belong to the compound analysis, not this relation.

Direction is explicit and one-way: analysed form → lemma/base.
Reverse traversal is a consumer decision.

## Guards encoded in validation

- **Stem sharing ≠ meaning equivalence.** `meaning_equivalence` may be
  true only for inflection within one lexeme. Derivation and
  compounding change meaning and can never assert it. There is no
  `stem_sharing` kind: shared stems are evidence, not a relation.
- Inflection requires the same lemma on both ends and nonempty
  features; derivation requires a new lemma; `lemma_of` requires the
  target to be the citation form.
- Ambiguity is represented as multiple relations for one surface
  (`MorphAnalysis.ambiguous`), never silently resolved by the schema;
  an empty analysis is `unknown`, distinct from a confident simplex.

## Contract mapping and open decision

`derivation` maps to the contract's registered `derivational` kind.
`inflection` and `lemma_of` are not in the contract relation registry;
they pass through as unknown kinds, preserved and flagged per contract
D4. **Decision for the owner:** add `inflection` and `lemma_of` to the
registry in a minor contract version (recommended once C7 emits them),
or keep morphology relations out of `RelationAssertion` entirely.
Until then the flagging behaviour is the honest state.
