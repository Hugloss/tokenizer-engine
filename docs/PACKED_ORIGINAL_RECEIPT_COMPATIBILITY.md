# Research evidence inventory — historical packed original receipts

**Source-bound review before implementation (2026-12-14).**
Starting from `main` `95ad3330fad3a3d04ec798203c3015e4619b2aee`.

The recently merged primary-receipt parser correctly recognizes exact
`receipt_<id>.json[.xz]`, `receipt_<id>_seedN.json[.xz]` and
`RECEIPTS_<id>.json[.xz]`, but accidentally no longer recognizes
**already-committed historical original packed receipts**. Confirmed
public GitHub source-tree examples include:

- `experiments/compound_ambiguity/receipt_009.packed.json.xz`
- `experiments/marker_free_compounds/receipt_011.packed.json.xz`
- `experiments/hybrid_compounds/receipt_012.packed.json.xz`

These paths are exact published original artifacts, not hypothetical
corpus downloads or fitted models. The new omission reports
`original_receipt_not_committed` despite the existing original bytes.
It arose from a filename **classification contract**, not an empty
original experiment directory.

## Narrow proposed fix and negative controls

Keep exact ownership matching and no second file read/source scan. Admit
the two *specific historical extension forms* `.packed.json` and
`.packed.json.xz` under the already validated exact primary (or
independently named component) receipt stem. Continue to reject different
experiment IDs, unrelated component stems, arbitrary suffixes, replay
files, backup names and `PRE_RENUMBER` archives as evidence for another
primary study. Preserve independently qualified multi-seed and plural
receipt matching from the preceding merge.

Regressions should cover numeric EXP009/011/012 and WSD original IDs,
component-only packed receipts that do not qualify their parent, and
malformed near-misses. The existing immutable `EvidenceFamily` and
read-only `StudyRecord` output remains unchanged except for accurately
classified existing receipt paths and missing-evidence flags. The original
receipts and all historical experiments remain byte-for-byte unchanged.

**No measured speedup, new Swedish source validation, model promotion or
tokenizer quality claim.** Do not treat recognized file names as proof
that their contents have independently passed receipt audit; their
original study auditors remain authoritative.
