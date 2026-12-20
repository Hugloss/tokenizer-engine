# TAXONOMY004 — Nordic vocabularies and independent evidence

> Historical research. Follow the [current ownership handoff](TAXONOMY006-ownership-handoff.md).

Date: 2026-12-17. Documentation-only; publisher listings inspected, no artifact downloads or measured improvements.

## Verified discovery
- https://finto.fi/yso/en/index?clang=sv — YSO/ALLFO, Swedish, Finnish, English and Northern Sami; publisher lists CC BY 4.0 and RDF/XML/Turtle exports. Derived from YSA and Allärs; links to Library of Congress subject headings. Verify release bytes, attribution and artifact-specific notices.
- https://finto.fi/koko/en/index/A — KOKO, merged Nordic domain ontologies, Swedish included; publisher lists CC BY 3.0 and RDF/XML/Turtle exports. Includes YSO plus health, transport, environment, museum, photography and other vocabularies. Do not count KOKO and YSO as independent corroboration of shared concepts.
- https://esco.ec.europa.eu/en/use-esco/download and https://esco.ec.europa.eu/sv/use-esco/download — language-specific CSV/ODS and multilingual RDF exports; delta files document changes. Download workflow requires privacy acceptance and email; no submission performed. Rights and exact release pending.
- https://arbetsformedlingen.gitlab.io/taxonomy-dev/projects/jobtech-taxonomy/about/esco-occupation.html — JobTech explicitly represents ESCO occupations and mappings. Track imported versus locally authored assertions separately.
- https://www.w3.org/TR/skos-reference/ — standard for typed labels and concept mappings. exactMatch is symmetric and transitive; closeMatch is symmetric but not transitive. Do not equate either with context-independent lexical synonymy.

## Remaining discovery backlog (not verified in this cycle)
SALDO, SALDO Morphology, Blingbring, Swedish FrameNet, Flex, SAOLhist Plus, Diachronic Pivot, LEXIN, Swedish Names, MAÞiR, SALDO Examples, Aventinus; Svenska ämnesord, EuroVoc, Rikstermbanken, SCB SNI/SSYK, AGROVOC, GEMET, Swedish MeSH, Socialstyrelsen termbank, ETIM, ECLASS, UNSPSC, IATE, EU Vocabularies. Investigate individual artifact rights and versioned exports; no counts asserted.
Implementation leads: https://github.com/omwn/cygnet, https://github.com/omwn/omw-data, https://github.com/globalwordnet/english-wordnet, https://github.com/commonsense/conceptnet5, https://github.com/tatuylonen/wiktextract, https://kaikki.org/, https://github.com/fnielsen/ordia, https://github.com/goodmami/wn, https://github.com/RDFLib/rdflib, https://github.com/NatLibFi/Skosmos, https://vocbench.uniroma2.it/. Review actual code and licenses before reuse; no compatibility claims.

## Reusable evidence contract
Keep source artifact, release, concept scheme, concept ID, raw label, language, label role, typed edge, direction, direct/inferred status, upstream assertion ID, extraction method and license separate. Unknown lineage is not independent by default. Deduplicate identical assertions within release and trace copied assertions across releases and aggregators. Retain source-specific disagreement. No network resolution of RDF imports by default; bounded offline parsing. Keep original Unicode and byte reconstruction unchanged.
SKOS labels are lexical candidates, not gold synonyms; hidden labels are not necessarily spelling errors. Do not turn broader/related links into equivalence, or assume a missing edge is a negative. XBRL presentation/calculation edges remain distinct from SKOS semantic edges. Keep explicit and inferred exactMatch edges distinguishable; cap traversal and quarantine contradictory mappings.

## Frozen experiment proposal
Compare unchanged baseline, each individual source, naive source voting, lineage-deduplicated voting, and typed context-aware evidence. Include equal-coverage controls and abstention; use three fixed seeds and two CPU cores. Split by concept family, compound components and upstream provenance, freeze test before tuning. Evaluate exact reversible segmentation, unseen heads/modifiers, synonym vs related discrimination, contextual sense accuracy and coverage; report downstream SNI/spare-parts/Kontoplan separately and preserve negative results. Metaphors require independent contextual gold, not taxonomy edges. EvalShot evaluation must remain independent of imported training evidence.
Synthetic post-review cases: A closeMatch B and B closeMatch C must not infer A closeMatch C; A exactMatch B and B exactMatch C may infer A exactMatch C but not lexical synonymy; copied ESCO assertion in JobTech contributes one lineage vote; independent locally authored assertion may contribute separately if provenance supports it; unknown lineage abstains from independent count; broader edge must not become synonym; same spelling across distinct concept IDs stays ambiguous. These are proposed tests, not executed tests.

## Review status
Publisher listings and standard checked; no source bytes, checksums, license clearance for intended ML uses, code inspection of external projects, implementation or benchmark runs. Existing TAXONOMY001–003 remain unchanged. Next: verify artifact-level rights and download a pinned YSO export, then implement a small offline synthetic SKOS fixture before any real-data ingestion.
