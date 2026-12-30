# C7/C8 source preflight — 2026-12-30

**Evidence class: source observations, no score or holdout qualification.**
The source owner registered the two selected candidate originals and one
unselected companion in [data-index #506](https://github.com/Hugloss/data-index/pull/506)
(merge `081375eb4395b2218d22879040b251220c688912`).
[data-acquisition #605](https://github.com/Hugloss/data-acquisition/pull/605)
(merge `9e814cb939cdf22c24386c9004f27abf641f7bdb`) verifies the exact
metadata selection and reused the existing native byte verifier against the
two original publisher blobs. Keep the source identities, pin values and rights
evidence in the owning register, not here. No acquisition receipt or approval
for an independent gold run is asserted by these observations.

## Source-owner observation, before prediction

Native two-core Python 3.12.16 scan of the three exact upstream Git blobs
observed the following aggregate structure. These are counts of source
records, not independently adjudicated examples, unique lexemes or a test set.

| Source view | Physical records | Unique exact rows | Fields |
| --- | ---: | ---: | ---: |
| Selected UniMorph inflections | 131,697 | 130,338 | 3 |
| Selected MorphyNet derivations | 9,244 | 9,244 | 6 |
| Unselected UniMorph derivation supplement | 9,448 | 9,448 | 4 |

- Inflections: 98,413 exact forms, 12,520 exact lemma spellings, 79,429
  surfaces with one unique annotation and 18,984 with multiple distinct
  annotations, including 2,888 with multiple lemma spellings.
  Duplicate rows do not increase support. Full tag inventory contains
  43 distinct strings; unsupported features must not be silently dropped
  to improve exact-feature scores.
- Selected derivation rows contain base, derived form, source POS, target
  POS, affix and type. There are 8,990 NFC/casefold-normalized targets,
  of which 8,741 have one relation and 249 multiple relations.
  There are 7,334 suffix and 1,910 prefix records. The current analyzer
  only implements derivational suffix features; do not silently relabel
  prefixes as suffixes or count them as qualified.
- The unselected companion and selected derivation file have 9,366 and
  9,190 distinct NFC/casefold-normalized source-target pairs respectively.
  **9,182 are shared**; this leaves 184 companion-only and eight
  selected-only pairs. The sources are overwhelmingly related, not two
  independent gold votes. This normalization is a conservative grouping
  diagnostic, not lexical identity.
- Union-find over observed inflection and derivation edges from all three
  views gives 106,525 nodes in 10,970 connected components; largest sizes
  253, 227, 221, 209, 205, 197, 172, 158, 157, 155. These components do not
  establish root completeness or disjointness against previous experiments.

The offline `experiments.morphology_source_preflight.source_preflight` helper
reproduces these aggregation definitions on explicitly pinned supplied
bytes, without returning raw rows or performing a prediction. Its automated
tests use fictional data. Keep originals and any source-owner receipt private;
do not infer gold evidence from a metadata match.

## Remaining qualification

1. Obtain the actual source-owner receipt and independent decision for the
   local evaluation scope. Verify byte pins and permitted output separately.
2. Before any inference, audit previous development sources, reserve lexical
   families, freeze a deterministic cohort and feature mapping, and retain
   counts of ambiguous or unsupported cases. The single-gold scorer requires
   unique surfaces; do not silently discard ambiguities or condition the
   denominator on correct predictions.
3. Independently review distinct-lexeme pairs, derivative prefix/suffix
   treatment, analyzer lexicon and compound baseline/candidate. Never load
   held-out paradigm answers in the producer. Keep a separate development
   cohort, preregister the exact split guard, and add the gold receipt path
   with independent replay without promoting the authored-only helper.
4. Run C7 and C8 separately on the frozen cohort, preserve negative results
   and report both full-denominator exact features and base accuracy plus
   coverage and paired compound split changes.
5. For #162, the existing Eukalyptus source is related to the already
   exposed SweWiC benchmark. Audit source document, normalized surface and
   sense inventory overlap; no fresh sense-ID score has been produced.
