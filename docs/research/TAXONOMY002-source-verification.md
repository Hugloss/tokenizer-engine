# TAXONOMY002 — Source verification follow-up

> Historical research. Follow the [current ownership handoff](TAXONOMY006-ownership-handoff.md).

2026-12-17. Evidence: indexed publisher pages; direct homepage access returned CAPTCHA. No downloads, license approval, extraction or benchmarks completed.

## Verified listings (not verified file bytes)
- https://taxonomier.se/ — indexed news dated 2026-09-09 announces FINAL updates for INK2–4, N8/N12, K2/K3 and audit reports. Site predates 2026; updates are new, not necessarily the site.
- https://taxonomier.se/taxonomier.html — FINAL catalog, glossary, documentation and archives. Use lowercase canonical path.
- https://taxonomier.se/taxonomier-ink2-20240912.html — lists inkomstdeklaration-2-2024-09-12.xlsx, delade-begrepp-rapporter-2026-08-31.xlsx, ink2-forteckning-skillnader-2022-09-12-vs-2024-09-12.xlsx, instance examples and current package. Publisher suggests Arelle for package reading.
- https://www.taxonomier.se/taxonomier-ink3-20240912.html and https://www.taxonomier.se/taxonomier-ink4-20240912.html — shared workbook also listed; deduplicate by verified checksum, not filename alone.
- https://taxonomier.se/taxonomier-ink4-2026-pwd.html — draft package taxonomi-paket-2026-pwd_rev20260513.zip and change workbook. Keep PWD distinct from FINAL; do not infer status from dates or assume every package member is FINAL.
- https://taxonomier.se/dokumentation.html — base-concept specification dated 2026-08-31 and historical versions; N8/N12 guides.
- https://www.taxonomier.se/faq.html — BAS references in statistics and annual-report taxonomies; wildcard account patterns such as 106x must remain patterns, not exact account labels. Validate mappings and distinguish reference guidance from gold classification.
- https://taxonomier.se/tillampning.html — iXBRL examples for undefined concepts, modified headings and note links. Modified-heading example taggning-exempel-5-rev20240214.xhtml and corresponding .xbrl are candidates for contextual equivalence and scope-change tests. Do not assume changed headings are synonyms.

## Next extraction gate
Record exact download URL, retrieval time, HTTP outcome, publisher, release status, SHA-256, byte size, license URL/text version and permitted uses per artifact. Unknown rights or CAPTCHA means blocked, not empty dataset. Do not bypass CAPTCHA. Obtain authorized copies if needed. License link is advertised on INK pages but terms not verified.

## Additional evaluation
Separate concept identity, label equivalence, broader/narrower meaning, accounting references and presentation relationships. Test BAS mapping with exact and wildcard references separately; avoid treating missing references as negatives. Hold out entire concept families across releases and domains. Compare Arelle-based offline extraction with simple XML adapter only after rights and package access are established. Preserve all failed retrievals and zero measured results explicitly.
