# SweFN 2.0 sense-ID data admission — negative qualification (#162)

2027-01-01. **Preflight completed; cohort not admitted; no prediction or
accuracy run.** This is a new, source-specific offline alignment check,
not a revision of the frozen sense-ID scoring protocol or a new data catalog.
The producer, threshold, and original protocol are unchanged.

## Source and audit boundary

- Selection TOK-D028 and operator-approved private evaluation:
  [data-index #537](https://github.com/Hugloss/data-index/pull/537),
  with its original-byte history in
  [data-acquisition #563](https://github.com/Hugloss/data-acquisition/issues/563).
- Historical-exposure-only replay scope for TOK-D031:
  [data-index #538](https://github.com/Hugloss/data-index/pull/538),
  merge `69a907967b9f87d89dcf1f1e24ad2305c9adeb75`.
  The index register and intake plan SHA-256 at that revision are respectively
  `58d0945a61d9f51161a13d78f6cfb22a637b6add113c72edc41ccf969613782f`
  and `be298292ce286eab658f010c1354869d6a69704ea0f94c997f6f6480e7a2e5ea`.
  Their exact Git objects were checked through the GitHub connector, not
  independently attested by the local native acquisition checkout.
- Both SweFN archives and the historical SweWiC archive were retrieved through
  the environment transport and matched exact previously observed publisher
  byte lengths and SHA-256 pins. Each was then verified in place by the
  existing data-acquisition caller-pinned original-byte machinery. The
  separate native receipt SHA-256s (JSON, TSV, exposure ZIP respectively)
  are `03a41a5c9dbfe68acbafca46050a803efccf09c639297de8156706771c2d538f`,
  `972ceb73620cc9637e090806fd64b31b0ed9e40df5a1db85fe5f8b9ee6a73a55`,
  and `7509bbe42c33312713d6103fd84a7dadf368d39449d47922c0c120530a503160`.
  These are caller-pinned byte receipts, not an independent rights, catalog,
  or publication-time attestation; a fresh direct-native transport was not
  available in this environment.
- Exposure scan over the exact pinned tokenizer main
  `f030107a259973d2c3a69cf828831aba32c99865` included all 1,487 Git blobs,
  27 compressed fixtures, 28,164,494 decoded UTF-8 bytes and 15,218 unique
  normalized lexical tokens (including source, test fixtures and receipts).
  File hashes and lengths were verified against the Git tree. This
  conservative current-tree exclusion is not proof of exhaustive history.

No publisher source rows, sentence or per-lexeme identifiers, vocabulary,
per-row hashes, or original archives are included here. SweWiC contributes
only exclusions: all 4,486 train, 500 dev and 1,000 test records were checked
through the existing historical archive/member/schema gate, projecting
16,766 distinct lexical tokens, 6,188 distinct normalized context records
and 2,875 distinct exact metadata sense identifiers. No SweWiC labels are
scored or used as predictor evidence. No model or threshold was fitted.

## Method and aggregate accounting

Require exact JSON/TSV frame ordering and lexical-unit multisets, then
intersect complete released example strings within each frame. Reject
duplicate frame names, repeated source records, malformed markup, non-single
targets, nonalphabetic target surfaces, D7 span mismatches, and any target
whose normalized exact citation form does not identify one and only one
SALDO lexical-unit ID in the frame. Require at least two distinct candidate
IDs for that normalized surface across the entire released frame lexicon.
Reject all repeated normalized aligned context records, even when the
other marker-aligned example has no eligible candidate. The same source in
two encodings is not two independently annotated votes.

The labels are conservatively **derived** from the manually marked target
and unambiguous exact LU membership, not inferred from a frame label alone
or independently adjudicated at each occurrence by two humans. Inflected
targets, ambiguous LU associations, and nonliteral matches are not forced
into labels. Apply prior normalized lexical surface, exact normalized
released-record and *any* candidate-ID overlap exclusions. Report the
remaining surfaces having two or more observed gold candidates separately.
No prediction participates in any exclusion. All counts below are
aggregate eligibility diagnostics; none is a sense accuracy denominator.

| Stage | Count |
|---|---:|
| Frame records (distinct names) | 1,329 (1,322) |
| Lexical-unit entries (both versions agree) | 39,212 |
| Examples in each publisher view | 9,018 |
| Exact cross-view matched examples | 8,982 |
| Ambiguous target alignments, before normalized-record deduplication | 486 |
| Unique aligned ambiguous candidate occurrences | 478 |
| Contrastive surfaces / occurrences before exposure filtering | 45 / 140 |
| Historical exact normalized record exclusions | 23 |
| Historical lexical-surface exclusions | 384 |
| Remaining after supplied exposure exclusions | 71 occurrences / 47 surfaces |
| Remaining two-or-more observed-sense targets | **17 occurrences / 7 surfaces / 14 sense IDs** |
| Admitted untouched original-document cohort | **0** |

Primary mutually exclusive alignment dispositions among the 8,982 matched
records: repeated source record 8; duplicate frame 46; nonconforming markup
953; not exactly one supported target 395; nonalphabetic target 1,618;
repeated/misaligned D7 targets 298; no unique frame LU 3,648; nonambiguous
candidate inventory 1,530; initially aligned ambiguous 486. Of those 486,
8 are repeated normalized aligned records; the 478 unique candidates have
407 historical exclusions (23 exact records and 384 lexical surfaces;
no additional candidate-ID-only exclusion in this run). Of the 71 remaining,
54 lack an observed alternative gold ID for the same surface. Counts follow
the ordered predicates in the checker, so overlap categories are not
independent prevalence estimates.

## Non-admission and next step

The source contains released example sentences but no canonical original
web/corpus document IDs, text or lineage for those examples. Exact equality
of released example records cannot certify upstream source-document
disjointness. No historical review currently attests exhaustive exposure
(including across editions/aliases); the resulting tiny contrastive subset
also cannot establish robust performance. This is a genuine data admission
failure under section 1 of [the frozen protocol](SENSE_ID_EVALUATION_PROTOCOL.md)
and [freeze contract](SENSE_ID_COHORT_FREEZE_V1.md), not a failure of a
particular model. Do not treat 17, 71, or 478 as independent scored gold.
Do not adjust an inference rule using these results, lower the admission
gate, claim an accuracy result or close the issue on this receipt.

The concrete alternative is a reviewed occurrence-annotated corpus with
original-document structure, e.g. TOK-D063 Eukalyptus 1.0.0, with a
reviewed SALDO candidate inventory (TOK-D042). The sources are catalog
leads, not admitted for this experiment merely by being listed. Because
SweWiC development/test material is partly derived from Eukalyptus,
validate document-level ancestry and exclude whole exposed documents
before contrastive targets or candidate inventory are frozen. Exact
edition, artifact, rights/use scope and overlap gates still apply. If
these cannot be established, obtain a separately annotated untouched
corpus rather than relaxing the original protocol.

## Local verification

Two CPU cores (Linux affinity 0,1; numerical thread limits 2), no hosted
workflow, no downloads or model inference by the test code. Standard-library
controls for alignment, independent cross-view agreement, duplicate records,
exact occurrence spans, all exposure axes, non-gold candidate exclusion and
native byte receipt scope:

```sh
PYTHONPATH=src:. taskset -c 0,1 python -m unittest \
  experiments.test_swefn_sense_preflight experiments.test_sense_freeze \
  experiments.test_sense_receipt experiments.test_morphology_prior_exposure -q
```

23 tests passed. The dependency-free package test suite passed all 894
tests with the optional PyTorch-dependent modules test_components,
test_legacy_algorithms and test_neural excluded (PyTorch not installed).
No claim is made about those modules or the full historical research suite.
The pinned source replay and exact aggregate accounting were also executed
on two CPU cores before the PR was opened. Private data stay outside Git.
