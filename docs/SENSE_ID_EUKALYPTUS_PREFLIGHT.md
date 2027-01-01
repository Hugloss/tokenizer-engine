# Eukalyptus / SALDO sense-ID admission preflight (#162)

2027-01-01. **Private source qualification and historical document lineage
reconstruction completed; no eligible high-confidence exact citation-form
cohort, no scored run.** Preserves the negative result under the original
[sense-ID protocol](SENSE_ID_EVALUATION_PROTOCOL.md) and
[freeze contract](SENSE_ID_COHORT_FREEZE_V1.md). No source material,
document IDs, candidate IDs, row hashes or private paths are published.

## Source and use boundary

The source register, selected editions, operator decisions and original-byte
pins are in [data-index #542](https://github.com/Hugloss/data-index/pull/542),
merged `8df6df7956a7bc63303aed3ea0648945313491e0`:

- Eukalyptus 1.0.0 is the only candidate gold release (TOK-D063).
- Eukalyptus 0.2.0 is *exposure only*; the SweWiC publisher identifies that
  mixed-licence historical beta as its development/test source. Do not
  turn the beta into a second gold source or label provider.
- The exact 2017-09-19 semantic SALDO LMF (TOK-D042) supplies all published
  alphabetic exact citation-form/ID associations for candidate lookup
  only. This is not an inflected-surface inventory or a second oracle.
- Exact SweWiC 2.0 and the earlier SweFN 2.0 paired views remain
  exposure-only for the selection (original scopes in data-index #537,
  #538). No new SweWiC/SweFN score or training was performed.

The catalog and intake SHA-256s at the selected revision are
`fb3f2c7f84a5fa61b5f527ab97d92020c0bbd6ab7e6af3eb77d8190f05a6ea59`
and `7bb577afed49e1e84fd1d90b4f0233c90c56cbd50ac4edf5e7c393c1fe7a4ba9`.
Selection digests TOK-D042 and TOK-D063 respectively:
`80039396412d1092ba2b737fc4d34725a9a9a36ff14fbf133b2fa7259babaadf`,
`f9f4cd3bfae1e7fffb3d6eb43a100bb99174a25441c5e5c3f5fade61a08eadbf`.

The environment transport retrieved the exact already observed Eukalyptus
1.0.0 and SweWiC archives; two separate responses for each newly selected
beta and SALDO semantic artifact matched byte-for-byte. The existing
data-acquisition native caller-pin verifier rechecked each local original.
Native receipt SHA-256s (current, historic, semantic inventory, prior
SweWiC) respectively:
`0f54d3aa8c7ca7e00096302d5df47b290171f782305699daa108959993c3961f`,
`a33ce7d1b12ae856e26cc05884dc8edfb1f3906aac4744e43e4170d488978223`,
`750a7aa371c4c419defcdd237909faf3cd67a304fc859a2fb3f411f0e75fa1d5`,
`1ab5897813c3019abc096c7a4fec4b6613b88f084bd41772d2442990858fe15d`.
The original SweFN native receipts were reused with re-obtained identical
bytes, not substituted with a newer edition. Original/receipt scope and
hash checks are performed by the source-specific preflight before parsing.
These are caller-pinned original observations, not publisher-declared
checksums, fresh direct-native transport, independently attested catalog
checkout or third-party rights authentication. No source-specific downloader
or new acquisition receipt issuer is introduced here.

## Complete-document lineage

Five annotation genres in each release have complete local source text
files. The 0.2.0 sentence IDs uniquely identify their source file prefix
(200 documents); 1.0.0 has 199 explicit subcorpus source identities. Every
annotated source matches the literal concatenated token stream after
removing whitespace. All 199 current names occur in the beta, and 160 of
them retain exactly the same non-whitespace source text.

For every SweWiC focus whose source metadata identifies Eukalyptus:
compare normalized word sequences against all old sentence variants
(literal word or correction) and contiguous sequences of the entire old
source file; exclude *all* corresponding old documents, even when a
context maps to multiple files. For the few contexts not exactly matched,
require an exact old annotated target+chosen sense and token-sequence
similarity at least 0.90. Exclude every old document containing the target
surface OR the recorded sense, not only the best-matching sentence.
The four fallback best matches were in the 0.939–0.947 range; this
supports a conservative candidate set, not a claim of literal equality.
An unresolved context returns no selected documents. Then retain only
unchanged current source documents with the same old identity, and exclude
any whole document with exact complete annotated sentence overlap against
any SweWiC context or previously marked SweFN target context.

| Lineage evidence | Count |
|---|---:|
| Historical SweWiC Eukalyptus-origin focus contexts | 2,392 |
| Exact beta annotation sentence match | 2,388 |
| Exact normalized full-source substring match | 2,309 |
| Either exact match (union) | 2,388 |
| Exact contexts with multiple document matches | 12 |
| Conservative fallback contexts | 4 |
| Old documents in exact matches | 172 |
| Current documents from exact matches | 171 |
| Old documents covered by fallback (overlapping previous exclusions) | 56 |
| Unresolved historical contexts after fallback | 0 |
| Current documents with unchanged complete non-whitespace source content | 160 |
| Remaining after unchanged-source and historical-document exclusions | **24** |
| Additional complete-sentence exact overlaps | 0 |

Document sets overlap; do not subtract the exact and fallback counts
independently. No source document was labelled or scored in this process.
This proves the observed cross-edition mapping/exclusions under the
specified algorithm rather than establishing exhaustive prior history,
original upstream HTML/PDF identities or unrelated aliases.

## Target qualification and negative result

Historical lexical exclusion also uses the exact current tokenizer main
`31f898d624d14746ad4b7e40b66b7f5bd2f063d9`: 1,490 exact Git blobs,
27 compressed fixtures, 28,192,446 decoded UTF-8 bytes and 15,242 distinct
normalized lexical tokens. All 5,986 SweWiC train/dev/test pairs are
replayed for 16,766 distinct lexical tokens and 2,875 distinct exact
metadata sense IDs. Both SweFN views contribute conservative prior marked
target projection (3,924 target forms, 2,229 matching inventory IDs,
5,661 normalized context records). No historical source is supplied as
new gold or model-facing evidence.

The semantic SALDO inventory parser observes 131,020 entries and distinct
sense IDs, 115,795 single-token alphabetic exact citation forms, 8,828
with multiple candidate IDs. Keep document/surface groups only when
every occurrence has quality 3 (at least two annotators without conflict)
or 4 (manually checked), a literal alphabetic form, exact membership in
the complete selected citation inventory, no unresolved reading correction,
and exact original-document D7 span alignment. Exclude any exposed
normalized surface or candidate ID, not only the chosen label. The
inventory counts are edition-specific and not a claim covering inflections.
No acceptance rule involves a prediction or observed accuracy.

| Disposition among the 24 remaining source documents | Alphabetic occurrences |
|---|---:|
| Total | 751 |
| No ambiguous exact citation-form inventory | 458 |
| Exposed repository/SweWiC lexical surface | 284 |
| Quality or exact inventory membership fails | 9 |
| Remaining (before or after SweFN exclusion) | **0** |

For the nine otherwise unexposed ambiguous citation-form appearances,
five are valid inventory labels but quality 2 (one annotator);
four have no matching selected candidate label (two quality 3, one
quality 2, one missing quality). No quality gate is lowered after observing
insufficient support. These are source-schema/qualification observations,
not per-occurrence sense accuracy or agreement scores.

## Validation

Two CPU cores (Linux affinity 0,1 and numerical thread limits 2), no hosted
workflow, no model inference, no source rows in Git. Private exact-source
preflight was executed on two cores. The offline source adapter returns
only aggregates; separate invented controls cover exact, ambiguous and
fallback document matches, changed documents, unresolved-context failure,
prior non-gold candidate ID exclusion, group-level annotation quality and
source alignment.

```sh
PYTHONPATH=src:. taskset -c 0,1 python -m unittest \
  experiments.test_eukalyptus_sense_preflight \
  experiments.test_swefn_sense_preflight experiments.test_sense_freeze \
  experiments.test_sense_receipt experiments.test_morphology_prior_exposure -q
```

33 focused tests passed. All 894 dependency-free package tests also
passed; the optional Torch-dependent modules test_components,
test_legacy_algorithms and test_neural were not executed (Torch not
installed). The full historical research suite was not run.

**Disposition:** document ancestry now has concrete cross-edition evidence;
the conservative candidate cohort is empty. Do not score, freeze an
empty cohort, tune on this material, report a model failure, promote a
default or close #162 on this evidence. A separate exact SALDO morphology
lookup could test inflected-form candidate coverage without introducing
gold labels, if source-specific use is approved and pinned. Otherwise
obtain a genuinely separate contextual sense-annotated corpus or an
independently human-adjudicated blinded cohort. No model or dataset
approval alone supplies missing independent annotation.
