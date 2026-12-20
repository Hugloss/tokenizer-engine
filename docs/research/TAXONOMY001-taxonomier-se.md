# TAXONOMY001 — Swedish structured semantic knowledge

> Historical research. Follow the [current ownership handoff](TAXONOMY006-ownership-handoff.md).


Date: 2026-12-17. Status: source discovery / proposed experiment; no measured results.

## Source inventory
- https://taxonomier.se/ — Swedish reporting taxonomies; previous discovery identified collaboration involving Bolagsverket, BFN, FAR, Finansinspektionen, Skatteverket and SCB.
- https://taxonomier.se/Taxonomier.html — candidate XBRL taxonomy packages (XML/XSD and linkbases).
- https://taxonomier.se/taxonomier-ink2-20240912.html — candidate shared concepts workbook; previously identified filename delade-begrepp-rapporter-2026-08-31.xlsx.
- https://taxonomier.se/dokumentation.html — documentation, historical releases and change files to investigate.
- Candidate domains: shared base concepts, K2/K3 annual reports, business statistics, income declarations 2–4, audit reports, historical versions and instance documents.

These are discovery leads, not verified downloads. Direct access previously encountered CAPTCHA; do not bypass it. Verify canonical URLs, publication dates (including reported September 2026 update), file availability, publishers, versions and license terms for extraction, ML training and redistribution before ingestion. No source files or third-party text are bundled here.

## Linguistic opportunities
Illustrative authored examples, not extracted or gold-annotated:
- årsredovisning: år + s + redovisning
- avskrivningskostnad: avskrivning + s + kostnad
- anläggningstillgång: anläggning + s + tillgång
- inkomstskattedeklaration: inkomst + skatt + e + deklaration (validate morphology)
- skattereduktion: skatt + e + reduktion
- koncernredovisning: koncern + redovisning
- fastighetsförvaltning: fastighet + s + förvaltning
- arbetsgivaravgift: arbetsgivare + avgift (surface/lemma alternation)
- ersättningsfond: ersättning + s + fond
- naturvårdsmark: natur + vård + s + mark

Preserve exact surface bytes, linking morphemes, lemma/surface distinctions, nested splits and ambiguity. Validate annotations rather than assuming every proposed split is correct.

Semantic examples to validate: nettoomsättning/omsättning, intäkt/inkomst, kostnad/utgift (related, not necessarily equivalent); tillgång/skuld (contrast); varulager/omsättningstillgång (candidate category relation); kundfordran/leverantörsskuld (hard negative for equivalence). Candidate hierarchy: tillgångar → anläggningstillgångar and omsättningstillgångar; former may include immateriella, materiella and finansiella tillgångar; latter may include varulager, kortfristiga fordringar and kassa och bank. Do not treat this illustrative hierarchy as extracted evidence.

## Reusable architecture
Source adapters (XBRL, spreadsheet, instance documents) → normalized provenance-bearing concept records → independent compound, lexical, semantic and contextual evidence consumers. Keep domain-specific data outside core tokenization algorithms. Preserve concept IDs, language, label role, definitions, references, relation type, source URL, release, checksum, license and extraction method. Distinguish presentation, calculation and definition arcs; none automatically implies synonymy or linguistic hypernymy. Treat labels as candidates, not gold synonyms. Parse XML without external entity resolution or uncontrolled remote fetches; bound archive expansion and reject path traversal. Preserve raw Unicode and record normalization separately.

## Research cycles / acceptance checklist
- [ ] Verify rights, access, source manifest and FINAL releases; record failures and checksums.
- [ ] Inventory files, extract unique concepts, labels, definitions and references; report counts and missing fields.
- [ ] Extract typed relationships with provenance; validate semantics manually.
- [ ] Build reversible compound examples, including linking morphemes, inflection and ambiguous splits.
- [ ] Build validated synonym, related-but-distinct, hierarchy and hard-negative examples; contextual examples only where permitted.
- [ ] Deduplicate across releases; group splits by concept family, compound components and near-duplicate labels; freeze held-out tests before training. Include unseen heads/modifiers and both-unseen cases, and cross-domain tests.
- [ ] Compare unchanged baseline, lexicon-only, compound-only, semantic-only and combined variants under identical seeds and two CPU cores. Prioritize accuracy over speed; report segmentation precision/recall/F1, exact reconstruction, semantic discrimination, contextual sense accuracy and coverage; report latency separately.
- [ ] Record all positive, negative and inconclusive outcomes, configurations and limitations; no promotion without held-out evidence.
- [ ] Review reusable integration in tokenizer-engine, downstream Kontoplan/SNI/customs/spare-parts evaluation in classification-engine, and independent Swedish language understanding evaluation in EvalShot without test leakage.

Expected benefit is a hypothesis: strongest for financial terminology, compounds and Kontoplan; possible transfer to SNI and other domains; weaker direct evidence for spare parts and metaphors. No claimed improvement yet. No runtime changes, dataset downloads or benchmark runs in this documentation-only proposal.
