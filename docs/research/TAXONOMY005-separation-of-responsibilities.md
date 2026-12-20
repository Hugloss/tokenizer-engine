# TAXONOMY005 — Separation of responsibilities

> Historical research. Follow the [current ownership handoff](TAXONOMY006-ownership-handoff.md).

2026-12-17. Architecture review, not implementation. Reviewed both TAXONOMY004 documents and pyproject.toml (Python >=3.11, no mandatory dependencies).

## Ownership and dependency direction
1. Acquisition: source-specific download, permissions, manifests, checksums and release pinning. Offline inputs only downstream.
2. Format adapters: XBRL, SKOS/RDF, CSV/XLSX independently convert artifacts to typed source assertions. Optional dependencies isolated; no tokenizer imports.
3. Evidence contract: dependency-light immutable records for concept identity, labels, typed edges, source lineage, release and uncertainty. No source-specific parsing or linguistic predictions.
4. Evidence compilation: normalize, index, deduplicate by lineage, retain disagreement; explicit policies for derived assertions. No network or classifier dependency.
5. Linguistic analyzers: compound segmentation, morphology, spelling, phonetics, semantic candidates and contextual sense selection remain independent consumers of evidence. No financial or occupational hardcoding.
6. Tokenizer core: reversible encoding/decoding remains independent of all above; optional analysis produces annotations, never changes byte reconstruction.
7. Applications: classification-engine owns SNI, BAS, customs and spare-parts labels, business rules and task metrics. EvalShot owns independent evaluation; no test answers imported as training evidence.

Dependency direction: adapters -> evidence contract <- compiler <- optional analyzers. Tokenizer core does not import adapters or domain applications. Applications compose capabilities through public interfaces. Physical repository split is deferred until interfaces and reuse are proven; avoid creating a new repository prematurely.

## Contract distinctions
Concept identity is scheme-scoped; XBRL uses expanded QName, SKOS uses concept IRI. Release and artifact identity are separate. A label is not a token, a concept is not a word sense, a source relation is not automatically a linguistic relation, and a BAS reference is not a class label. Keep source assertions immutable; derived hypotheses carry rule/version, input assertion IDs and uncertainty. No implicit synonym conversion or cross-source merge based on spelling. Preserve source-specific metadata without forcing it into core token types.

## Architecture acceptance tests (proposed, not run)
- Core imports and reversible roundtrip work without optional dependencies, evidence or network.
- XBRL and SKOS adapters independently produce equivalent contract shapes without importing each other.
- Adding a new adapter requires no changes to tokenizer core or existing adapters.
- Same spelling with different concept IDs stays ambiguous.
- XBRL presentation edge and SKOS broader edge remain distinguishable.
- Copied upstream assertions count once; unknown lineage is not independent corroboration.
- Removing one source does not disable unrelated analyzers.
- No BAS/SNI-specific logic or data in core or generic analyzers.
- Source permission gate blocks unauthorized artifact ingestion; parser tests use authored fixtures.
- EvalShot held-out cases never enter compiled training evidence.
- Optional analysis preserves exact input bytes and default tokenization behavior.
- Deterministic output under reordered inputs; preserve multiplicity and disagreements.

## Review and next gate
Both existing TAXONOMY004 documents remain intact: XBRL importer contract and Nordic vocabularies. Use TAXONOMY005 as the shared boundary proposal, not a replacement for their source-specific constraints. Next inspect existing public APIs and package layout, then implement the smallest shared contract and synthetic adapters in a separate implementation PR if appropriate. Run local tests on two cores before promotion. No source downloads, runtime changes, tests or measured accuracy improvements in this cycle. Rights/access blockers remain.

## Ownership reconciliation (TAXONOMY006 takes precedence)
Post-review discovered concurrent ownership handoff. The seven layers above are logical responsibilities, not all tokenizer-engine modules. data-index owns source discovery, rights and canonical IDs; data-acquisition owns retrieval and receipts; classification-engine owns classification XBRL interpretation. Do not implement competing XBRL adapters or acquisition/catalog code in tokenizer-engine. Tokenizer consumes admitted local artifacts and linguistic evidence only; SKOS linguistic interpretation remains here. ml-data-engine shared contract is proposed, not a dependency. Replace the earlier generic next-step adapter proposal with inspection of existing consumer APIs and synthetic linguistic contract tests; no cutover until the gates in TAXONOMY006 are satisfied. No repository creation or runtime changes.
