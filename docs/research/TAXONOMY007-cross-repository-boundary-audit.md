# TAXONOMY007 — Cross-repository boundary audit
2026-12-18. Read default-branch README excerpts of six repositories via GitHub. Documentation evidence only, not pinned source-code or runtime verification. TAXONOMY006 ownership takes precedence over earlier proposals.

## Existing contracts to reuse
- data-index: canonical editable catalogs, source identities, rights and metadata validation; no duplicate catalog here.
- data-acquisition: data_acquisition.catalog.read_index_snapshot and IndexSnapshot.source(source_id) are documented metadata-reference interfaces, not acquisition authorization. Original bytes in authorized external storage; receipt/hash is not permission. Do not duplicate downloader.
- ml-data-engine: README describes design only, no installable library or runtime API. Shared contracts require equivalent meaning demonstrated by at least two real consumers. Do not add dependency or invent a second general ML contract.
- classification-engine: documented Taxonomy, Taxon, CodeRef, Crosswalk, ClassificationScores and load_classification_catalog. Code identity includes scheme, edition, dimension and code. Crosswalk exactness requires verified correspondence; metadata loader is not code-list ingestion. Classification XBRL belongs here; tokenizer must not import it.
- tokenizer-engine: documented encode_utf8/decode_utf8, caller-lexicon-driven compounds module, optional neural pooling and encoder. Preserve exact bytes and default dependency-free behavior. Existing compound analyzer accepts consumer dictionary and frequency weights; prefer adapter to that interface over new compound implementation.
- EvalShot: frozen suites, adapters, independent oracles, scoring and receipts. PASS/FAIL/INCOMPLETE distinct. No evaluation answers in lexical training evidence.

## Integration gates
1. Pin exact owner revisions and inspect actual public signatures/tests; README evidence is insufficient to claim compatibility.
2. Resolve canonical source ID and artifact-specific use permission through owners; require verified local original and receipt. No new source catalog in tokenizer.
3. Linguistic adapter produces caller-owned lexical candidates and typed semantic evidence, not classification codes or gold synonyms. Keep source lineage and release; no network.
4. Reuse existing compound API; compare baseline with evidence augmentation, including unknown and ambiguous inputs, without modifying codec defaults.
5. Classification owner consumes optional pinned tokenizer interface; no reverse dependency. EvalShot independently freezes and scores held-out tasks.
6. Only extract shared schema after two real consumers demonstrate compatibility. No runtime cutover based on documentation.

## Review limitations
Potential historical ambiguity: ml-data-engine README broadly routes downloads to domain or external workspace; current data-index/data-acquisition ownership and TAXONOMY006 specifically route original-byte acquisition to data-acquisition. Do not treat older broad wording as permission to duplicate acquisition. Owner-side clarification may be needed. No owner repositories modified. No private source data copied. No implementation, tests, downloads, rights approval or measured gains. PR #121 was open, mergeable, eight changed files at pre-audit head 526023db9ae6d72845d50c67ef0ed1e478798f81.
