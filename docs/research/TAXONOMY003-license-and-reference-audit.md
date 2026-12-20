# TAXONOMY003 — License and reference audit

> Historical research. Follow the [current ownership handoff](TAXONOMY006-ownership-handoff.md).

2026-12-17. Publisher pages retrieved through indexed web access. No source artifact bytes retrieved.

## License discovery
The publisher's https://www.taxonomier.se/taxonomier-tillagg.html links to https://www.taxonomier.se/copyright.html (retrieved 2026-12-17). The latter permits copying and distribution of taxonomies and translations and certain explanatory or implementation-supporting derivatives, subject to retaining the required copyright notice and license paragraph and original taxonomy URL. Modification of the taxonomy itself is restricted, with a translation exception. Trademark publicity requires prior written permission. Additional terms are incorporated via https://www.xbrl.org/legal; warranty and liability exclusions apply.

This is a paraphrase for research planning, not the required license notice or legal clearance. ML training, extracted datasets, model weights and redistribution of separately licensed spreadsheets or examples are not expressly cleared by this review. Keep ingestion and publication gated pending artifact-specific terms and confirmation of intended uses. Do not remove notices or publish modified source taxonomies. Store exact required notices with permitted copies; retain source URL and version. No third-party dataset content committed.

## Source inventory correction and additions
- https://taxonomier.se/taxonomier-info-final.html is the explicit FINAL catalog. The previously recorded uppercase /Taxonomier.html is also indexed; do not assume lowercase canonicalization without checking redirects.
- https://taxonomier.se/dokumentation.html lists framework architecture and base-concept specifications dated 2026-08-31 plus historical versions, including 2017 architecture and 2019 base concepts.
- https://taxonomier.se/taxonomier-paket-final.html lists historical packages. Its revision heading and linked filename use different dates; record both, verify archive metadata, and do not infer package contents from names alone.
- https://www.taxonomier.se/taxonomier-tillagg.html lists supplementary taxonomy for undefined concepts, note links, heading changes and tagging status; candidate workbook utokadinformation-2017-09-30.xlsx and explicit archive URL https://xbrl.taxonomier.se/taxonomi-paket/taxonomi-paket-2021-10-31-rev20220224.zip. Availability of bytes untested.
- https://www.taxonomier.se/omwebb.html identifies publisher contact routes for rights clarification. No contact sent.

## BAS ambiguity (publisher FAQ)
https://www.taxonomier.se/faq.html distinguishes exact subaccount (1068), main account pattern (106x), group (70xx) and inclusive group range (70xx-76xx). A reference can cover only part of an account; overlapping references are explicitly possible. Therefore preserve raw notation, parsed range, concept ID, version, provenance and unknown/partial scope. Do not expand ranges into unconditional positive labels or treat nonreferences as negatives. Use weak supervision, multi-label candidates and abstention. Evaluate exact references separately from ambiguous ones, with independently validated gold labels.

## Post-review gates
- [x] Locate and read publisher copyright page.
- [x] Identify explicit conditions and unresolved ML rights.
- [x] Identify official FINAL catalog and reference ambiguity.
- [ ] Verify incorporated legal terms and artifact-specific permissions.
- [ ] Retrieve authorized files and verify SHA-256, versions and notices.
- [ ] Implement parser and evaluate on synthetic fixtures before permitted real data.
No measured improvements, runtime changes or tests in this documentation cycle.
