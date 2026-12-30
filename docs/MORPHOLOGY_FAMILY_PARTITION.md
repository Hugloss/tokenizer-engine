# Morphology family partition (proposal, no gold score)

Before C7/C8 evaluation, use `experiments.morphology_partition.propose_family_partition`
with the source-owner-approved original bytes and **an explicitly reviewed prior
exposure inventory**. Until that gate is met, exercise fictional inputs only.
The planner shares the source layout and normalized connected-family calculation
with `morphology_source_preflight`; it does not download data or produce an
acquisition or qualification receipt.

- Before observing predictions, select and record a seed and intended heldout
  percentage (integer 1–99). Assign whole connected families by a deterministic
  hash threshold; this is a family fraction, not a guaranteed row fraction.
- Any component touching a supplied prior-exposure word is excluded. The
  supplemental derivations contribute grouping edges only, not additional gold.
  The private membership lookup returns `None` for words outside the observed
  graph. A nonmatch or empty exposure list is not proof of independence.
- The aggregate report binds exact input SHA-256 pins, normalized exposure
  digest, split parameters and all family assignments; it records unmatched
  exposure, physical/unique row counts and empty arms. It never asserts that
  a holdout is verified. Keep membership and input lists outside Git.
- The partition is **not the gold cohort**. Next independently review exact
  source/permission/receipt, prior research exposures, feature mapping, ambiguous
  and unsupported rows, distinct-lexeme pairs, and the final candidate/lexicon
  configuration. Do not construct the inference lexicon from heldout answers.
  A supplied independent citation-form lexicon must have no heldout form→base
  mappings; report known-base coverage separately. C7/C8 scores and the paired
  compound split guard remain unmeasured.

Verification: `python -B -m unittest experiments.test_morphology_source_preflight
experiments.test_morphology_partition` from the checkout (single command line).
Fictional regression controls cover exposure bridges, duplicates, empty arms,
canonical normalization, exact source pins and deterministic assignment.

## 2026-12-30 primary-original receipt and preflight checkpoint

[data-acquisition #608](https://github.com/Hugloss/data-acquisition/pull/608)
merged at `e8aba97cbf363cd00484a12624b5d169ef38ee1a`. Its native
morphology adapter resolves only the selected C7/C8 originals using the
reviewed index checkout, immutable publisher links and exact byte pins.
Four new and 158 focused tests passed on two CPU cores; no hosted run.
The two previously observed publisher originals were separately reused
and verified through the source owner's generic verified-byte acquisition
path, **not** presented as a fresh download or native index-checkout run.
Existing connector-fetched catalog blobs matched the actual reviewed
index commit `8841187ce3c8c1f8829bdb30592b764c6c7acacd` (register blob
`ef572b8978269a1d6c071356f43d700afc3558c9`, intake blob
`5c550f652fd6cecc7a44924de7e327efcf48b1ec`). The index was not available
as a genuine native checkout in this environment. No private originals
or full receipts are committed.

| Source | Primary bytes verified | SHA-256 of private caller-pinned receipt |
| --- | ---: | --- |
| TOK-D096 (C7) | 4,590,664 | `8a7b1538c5062e0d35ceb28ca90dcfd4f3e544229cac6919e39939d2533c2d8c` |
| TOK-D097 (C8) | 302,907 | `fd83de4de50d972f99c52edab7b7d2fda5ba800047dce7d77244bd9f7018519d` |

Both receipts have downloaded=false, catalog_independently_attested=false,
rights_independently_authenticated=false and training_authorized=false.
The continuation instruction was interpreted narrowly as permitting this
private noncommercial evaluation scope with aggregate outputs only, not
licensing advice, permission for other sources, training or redistribution.
The unselected UniMorph derivation supplement was excluded entirely.

Primary-source-only preflight using exact main preflight blob
`70e4e187af5c18f36638223a3fbf874d5dc47d4c` on two cores:

| Diagnostic | Result |
| --- | ---: |
| Inflection physical / unique rows | 131,697 / 130,338 |
| Inflection forms / lemmas | 98,413 / 12,520 |
| Ambiguous surfaces / multiple-lemma surfaces | 18,984 / 2,888 |
| Derivation physical / unique rows | 9,244 / 9,244 |
| Normalized derivation targets / multiple-relation targets | 8,990 / 249 |
| Observed family components / nodes | 11,021 / 106,445 |

This is a source diagnostic, not independent gold, a partition or an
accuracy score. No inference lexicon or test answers were constructed.

Remaining qualification order for #158 and #159:
1. On a genuine reviewed data-index checkout, invoke
   `data_acquisition.morphology.acquire_morphology` with matching register
   and selection SHA-256 pins, using the existing exact originals if retained;
   save the resulting native receipts outside Git. Repeat acquisition only
   if the originals are unavailable. Keep source-specific scope evidence.
2. Build and independently review the prior-exposure inventory (including
   roots, lemmas, forms and compound constituents from prior research and
   overlapping Wiktionary views). Do not use an empty inventory to assert
   independence. Do not include the unselected supplement in scoring.
3. Independently review a citation-form lexicon with no heldout answer
   mappings; freeze supported feature/relation mapping, ambiguity and
   exclusions, family-disjoint gold, distinct-lexeme pairs, analyzer/lexicon,
   baseline and compound-split guard before running inference.
4. Use the existing native morphology evaluation and receipt machinery,
   report C7 accuracy and false merges plus C8 derivation accuracy and
   paired split guard, and retain aggregate and unsuccessful results.
   Close only when the corresponding independent qualification exists.

## Source-case proposal v1 (freeze before model inference)

`experiments.morphology_source_cases.propose_source_cases` projects the
source schemas into task labels without a lexicon or predictions. It returns
a private proposal and an aggregate report. This protocol is deliberately
not a general grammar or gold adjudicator.

- C7: from UniMorph noun labels project number and definiteness (both
  nominative and genitive; case is not scored); finite indicative and
  subjunctive verb labels project tense (voice, mood and number are not
  scored); adjective labels project degree (positive, comparative,
  superlative, not agreement). Unsupported/nonfinite bundles remain
  counted; do not score them as if they were finite tense.
- C8: use MorphyNet source-to-target suffix edges in reverse analysis
  direction (derived form → base), retaining the raw suffix label. Prefix
  rows are outside the declared suffix task and are counted. Do not select
  only suffixes or POS that the current analyzer supports. Nonliteral
  suffix labels are retained, not repaired to match the model.
- Group original rows by NFC/casefolded target surface only to detect
  aliases; do not rewrite exact forms. Citation identities, unsupported
  or conflicting readings and different exact spellings/POS are counted
  as exclusions. Equivalent projected feature bundles collapse only when
  exact surface/base/POS and projected features agree. A supported reading
  mixed with an excluded reading is not silently selected.
- Return separate task/arm case tuples via `proposal.proposed_cases` with
  the primary-only `Partition`. Same-spelling overlap between tasks is
  reported, not shuffled into a duplicate combined cohort. A foreign
  source pin, inconsistent family arm or missing member is rejected.
  The independent reviewer must still freeze the real exposure inventory,
  citation lexicon, ambiguity/feature decisions, distinct-lexeme pairs,
  model/compound settings and gold before scoring. No labels or member
  maps in Git; only privacy-reviewed aggregate counts.

This is a fixed-dimensional source projection, not full morphological
tag accuracy. The proposed cases do not grant rights, establish a
held-out cohort or determine labels by predictions.
