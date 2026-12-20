# TAXONOMY004 — Offline XBRL importer contract

> Historical research. Follow the [current ownership handoff](TAXONOMY006-ownership-handoff.md).

2026-12-17. Design only; no implementation or benchmark claimed.

## Scope
Start with authored synthetic XSD and label linkbases. Prefer an offline Arelle adapter for full DTS resolution; a minimal parser must explicitly reject unsupported constructs rather than silently produce incomplete records. No remote resolution, archive extraction or real source ingestion in the first prototype.

## Record contract
Concept identity is expanded QName (namespace URI, local name), not schema element ID or prefix. Store release separately. Resolve locator fragments against the containing document and schema IDs; resolve xml:base only within an explicit local manifest. Preserve label text, xml:lang (including inherited language), resource role, extended-link role, arcrole and provenance. Preserve one-to-many locator/resource labels within each extended link; do not assume xlink:label is globally unique. Retain raw text and separately normalized NFC text. Distinguish documentation labels from references. Store source document digest and logical path. Missing or unsupported information must be explicit.

## Synthetic acceptance matrix
| Case | Expected |
|---|---|
| Swedish Unicode and decomposed accents | Raw text retained; NFC separate |
| Same local name, distinct namespaces | Distinct concepts |
| Different prefixes, same namespace | Same QName |
| Same label text, distinct concepts | No merge |
| Multiple labels and languages | All retained |
| Reused xlink:label across extended links | No cross-link association |
| Multiple locators with same label | Preserve valid associations |
| Unresolved locator | Explicit error, no fabricated concept |
| Presentation vs calculation vs definition | Typed evidence, no synonym inference |
| Historical releases | Versioned provenance |
| Missing references | Unknown, not negative |
| DTD/external entity | Reject before resolution |
| Remote or escaping local locator | Reject |
| Malformed XML | Explicit failure |
| Repeated import | Stable ordering and identical output |
| Prohibited/overridden arcs | Resolve via conformant processor or reject unsupported input |

## Review findings
A naive label-to-concept dictionary loses multiplicity and namespace identity. A naive XML parser also cannot claim full XBRL conformance: taxonomy packages, imports, arc equivalence, priority, prohibition, effective relationships and reference resources require explicit handling. Compare prototype output against Arelle on synthetic fixtures before enabling real data. Bound input sizes, element counts and output associations. Do not equate XML-normalized text with original file bytes; preserve artifact digest separately.

## Gates
Route implementation to the classification consumer. Keep XBRL parsing outside the tokenizer. Run unit tests and adversarial fixtures locally on two cores; record exact commands and failures. Only then add permitted source artifacts, evaluate extraction coverage and proceed to compound/semantic benchmarks. License and source access blockers from TAXONOMY003 remain. This document preserves the previously unsaved test plan and extends it; no tests executed in this cycle.
