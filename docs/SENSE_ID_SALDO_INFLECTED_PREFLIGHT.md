# SALDO inflected-form and example-record sense admission preflight (#162)

2027-01-01. **Private qualification completed; no admitted or scored
cohort.** This extends the [Eukalyptus preflight](SENSE_ID_EUKALYPTUS_PREFLIGHT.md)
without changing the original [protocol](SENSE_ID_EVALUATION_PROTOCOL.md)
or [freeze contract](SENSE_ID_COHORT_FREEZE_V1.md). No training, producer
inference, accuracy claim, promotion, publisher rows or per-row identities.

## Qualified originals and scope

[data-index #545](https://github.com/Hugloss/data-index/pull/545),
merged `9b08c153bc2077a16556d1007b11cb8f8c51bf48`, owns both selected
2017-09-19 publisher editions (Språkbanken Text; publisher lists CC BY
4.0). TOK-D002 supplies inflected candidate lookup, never gold; TOK-D101
supplies sense-linked lexicographic example records for private
qualification only. Neither scope permits training or source-row publication.
TOK-D042 remains semantic candidate lookup only. Eukalyptus 1.0.0 remains
candidate gold, 0.2.0 historical exposure only. SweWiC and previously
inspected SweFN are excluded, not rescored.

| Source | Bytes | Observed SHA-256 |
|---|---:|---|
| TOK-D002 saldom.xml | 254107385 | `8e484c61722e6ac1b40812aa09d9bea56852c178a95754d7406e752943ea05b2` |
| TOK-D101 saldoe.xml | 1140446 | `b7c3749309bbc3e4b8b4749f5874dc7e5d408b1b67f55e135a8dc4ee44db1930` |

Both new artifact identities match two independently retrieved responses
for each artifact. The existing data-acquisition stream verifier and
byte verifier rechecked the local originals. Native receipt digests
morphology and examples, respectively:
`dec241345e9f8389eefb5dc94ca42213c0916984d02cfa9017a2d8dc96d57176`,
`59d5c2afd671d4150fccb8f1c8f9e2ff946bd15144d31c9a42a7c7a7b11586ff`.
These attest caller-pinned observed bytes; not publisher-declared
checksums, fresh direct-native transport, independently attested catalog
checkout or third-party rights authentication. The previously documented
Eukalyptus/SALDO/SweWiC/SweFN originals were reobtained at identical
hashes and their prior scoped native receipts checked again.

Exact catalog and intake SHA-256s:
`84a020bac33c76cda22cd7645fb2b696b8e830bf165240b735b535750688cb87`,
`864849e0e720ac4f402e6df28f72f20581baec88394e7dcb2b7f5df9de07ff74`.
Selection digests TOK-D002 and TOK-D101, respectively:
`e4875dca50ed6f0752acfae11ee87686f3e8012aaabcd4cc4c4d8093baa0e06a`,
`0f4d068304230ff13820a269fceaee05f706f848964fa2c8e6debb66bfe602a3`.

## Independence and candidate inventory

The full repository exposure snapshot used for lexical exclusions is
the exact 1,493 Git blobs of tokenizer-engine main
`d770f2ec67f179d96186d3262fd9319c0b44b56c`: 13,930,680 stored bytes,
27 compressed fixtures, 28,224,740 decoded bytes, 15,273 unique
lexical tokens. The repository inventory and exposure digests respectively
are `2827c68672189c66c1d3708f98e6a0a6db61f348543900b540e8694b922c2949`
and `66397b35fb419aba7fd28f564b24c0bdd6a9ea11a1e28a9afccd771802295f03`.
This snapshot is not exhaustive historical exposure (deleted material,
external review or private runs may not be represented). SweWiC supplied
6,188 normalized context records, 16,766 lexical words and 2,875 sense
IDs; SweFN supplied 5,661 marked contexts, 3,924 surfaces and 2,229 sense
IDs. The prior document lineage replay reproduces 2,388 exact union
matches and four conservative fallbacks (2,392 contexts, zero unmapped);
24 unchanged current documents remain after exclusion.

Join exact published morphology lemgrams to every associated semantic
sense ID; never choose only the context label. Union exact alphabetic
NFC/casefold citation and inflection associations across lemgrams. If
any linked morphology entry cannot be resolved, discard that queried
surface's inventory as incomplete. Reject duplicate morphology lemgrams.
Retain all semantic citation aliases for an additional exposure exclusion.

| Inventory observation | Count |
|---|---:|
| Semantic entries / distinct IDs | 131,020 |
| Distinct semantic lemgrams | 128,036 |
| Semantic lemgrams linked to multiple sense IDs | 7,236 |
| Semantic entries with no lemgram / multiple lemgrams | 1 / 5,220 |
| Morphology entries / distinct lemgrams | 128,036 |
| Morphology entries with no lemgram / multiple lemgrams | 0 / 0 |
| Lemgrams exclusive to either inventory | 0 |
| Normalized alphabetic entry/form associations | 1,001,244 |
| Queried surfaces across both sources | 2,905 |
| Morphology entries matching query surfaces | 9,393 |
| Complete candidate surfaces | 2,854 |
| Ambiguous candidate surfaces | 1,463 |
| Queried incomplete morphology surfaces | 0 |

## Eukalyptus result

| Disposition among the 751 alphabetic occurrences | Inflected | With citation-alias exclusion |
|---|---:|---:|
| Prior lexical surface | 569 | 580 |
| Prior candidate sense | 4 | 0 |
| Not ambiguous | 154 | 154 |
| Annotation quality or candidate inventory | 23 | 16 |
| Otherwise survives all supplied exclusions | **1** | **1** |

The earlier citation-only preflight returned zero. The recovery here is
one occurrence in one document of one ambiguous surface, before and after
the additional SweFN exclusions; no contrast surface or occurrence.
Disposition order explains the changed rejection categories. This is
candidate-inventory improvement, not demonstrated sense accuracy.
Historical exposure is incomplete; the occurrence is not admitted.

## SALDO example record result

The pinned example artifact has 3,334 entries with distinct attached
sense IDs, 4,489 nonempty example records. Each observed SenseExample
contains a text feature, without an original source-document identifier
or full original document. Single-bracket alphabetic items are interpreted
only as an observed marking convention (not independently adjudicated
target spans); use D7 to require the bracketed occurrence to be exactly
and uniquely aligned in the unbracketed context. Exclude normalized
duplicates across **all** records, including unaligned ones. Then check
the complete candidate inventory and exact prior context, target and every
candidate sense ID plus candidate citation alias overlap.

| Structure | Records |
|---|---:|
| No single bracket marker | 437 |
| Nonalphabetic marker | 643 |
| Target not uniquely and exactly aligned | 18 |
| Aligned marker | 3,391 |

| Disposition of 3,391 aligned records | Count |
|---|---:|
| Prior exact context (all current Eukalyptus sentences, all historical SweWiC focuses, marked SweFN contexts) | 2,439 |
| Duplicate normalized context | 148 |
| No complete ambiguous inventory containing the attached label | 523 |
| Prior surface or candidate sense | 195 |
| Candidate citation alias overlap | 19 |
| Remaining released records only | **67** |

Those 67 records span 65 distinct surfaces; zero surfaces exhibit
contrasting attached senses and zero contrast occurrences qualify. A
released lexicographic record is not a traceable complete source document.
Even with a contrast, this source would still lack the original document
identity and independently reviewed annotation/exposure evidence required
by the freeze. These are selection diagnostics, not gold coverage or
accuracy. The two sources cannot be combined into an admitted cohort.

## Verification and disposition

The source-specific qualifier is
`experiments/saldo_inflected_sense_preflight.py`. It rechecks scoped
originals and receipt identities before parsing; the streamed morphology
original is rehashed following the parse. It returns counts only, never
a cohort or a prediction. Eight authored-only new tests and 41 focused
tests including prior source/freeze/receipt checks passed. The local
dependency-free product suite passed 894 tests using two CPU cores.
Three optional neural test modules (test_components, test_legacy_algorithms,
test_neural) were not run because Torch is unavailable; the complete
historical research audit suite was not run. Catalog checks: 23 passed.
No hosted CI or producer training/inference.

#162 remains open on admission, not on permission to inspect the two
additional originals. The independent receipt auditor and freeze contract
are retained. The next viable external route is an authentic Swedish
SENSEVAL-2 SemTag test artifact and exact independently reviewed SALDO
mapping (the 2024 Swedish WSD study describes a manually mapped subset),
with upstream document identities, rights and complete exposure checked.
No accessible original/mapping pair has yet been established. Otherwise
commission a genuinely independent, blind human-annotated fresh
full-document cohort, excluding all known prior surfaces and candidate
senses before freeze. Do not weaken the frozen gates, invent missing
document IDs, or treat authored fixtures or model outputs as independent
gold.
