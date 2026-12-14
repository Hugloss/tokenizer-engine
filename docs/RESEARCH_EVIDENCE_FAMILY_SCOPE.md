# Research evidence families — cycle 022 (frozen preimplementation review)

Base `50f91837f3fe57b7ca939bd7ec02427a4ea032df` (merged WSD003 admission). **Scope: metadata provenance navigation only**, not training or new tokenizer/LM performance.

## Real source-tree problems, identified before implementation

1. `experiments/contextual_senses` contains two already frozen study families: `PROTOCOL_012.md`/`RESULTS_012.md` (primary EXP012) and `WSD001_PROTOCOL.md`/`WSD001_RESULTS.md` (secondary WSD001). Current `StudyRecord` exposes only the first family.
2. `experiments/sense_lexicon` has WSD003 primary protocol/results plus `LOOKUP_PROTOCOL_WSD003.md`, `LOOKUP_RESULTS_WSD003.md`, and `receipt_lookup_WSD003.json` for the *separate lexical-lookup component benchmark*. The old scanner includes the lookup receipt in the parent directory's undifferentiated `receipts` list and thus does not report a missing primary WSD003 receipt. It must not pretend component timing is an original WSD study receipt.
3. `audit_lookup.py` is an explicit auditor but the old generic `('audit.py', 'summarize.py')` detector omits it. Expose that audit artifact without pretending that auditor passing implies model quality.

## Public compatibility and acceptance

- Preserve all existing primary `StudyRecord` identities, protocol/results, read-only overview and old `receipts` member (all source paths), with no edits to historical experiments/PR #23.
- Add a **typed, immutable, public `EvidenceFamily` record** for every primary research family, separately frozen WSD family, and named component benchmark. Each must expose its exact source protocol/result, subset of receipts, verification, qualified gaps, and role. Materialize these from **one directory walk**, not rescans.
- Match only explicitly recognized *filename patterns*, not arbitrary substring heuristics. Require protocol/result IDs to match; reject duplicates/ambiguous mixed conventions; retain the four EXP collisions by unchanged directory identity. For unfamiliar supporting artifacts, keep them visible as unmatched rather than force-assigning.
- Expose `evidence_family_count` as derived inventory metadata; no manually duplicated editable global registry. Preserve backward-compatible `StudyRecord` constructor/tests.
- Add negative controls for mixed EXP012+WSD001, WSD003 + lookup benchmark with a specific receipt, unrelated/dangling component result, mismatched and duplicate primary identities, path symlinks, and source-scan count. Preserve absent receipts as limitations; no reconstruction of historical originals.
- Test on two CPU cores under two hash seeds; keep a qualified receipt distinguishing local reconstructed-source tests and exact GitHub tree evidence. No hosted Actions, no training or real Swedish acquisition.

**No measured performance optimization** is claimed in this cycle. Component benchmark performance already resides in WSD003's separate validated result/receipt.

## Post-implementation review and negative source limits

A complete GitHub branch-tree read found 19 experiment directories, **21** independently identifiable evidence families, four unchanged historical EXP-number collisions, no unknown review rows, and 35/35 local documentation links resolved. The two additional families are WSD001 in `contextual_senses` and `WSD003:LOOKUP` in `sense_lexicon`. Five *primary* studies have no receipt matching their own study identity, including WSD003 (its separately audited LOOKUP receipt cannot qualify that primary). This is a more conservative structural gap report, **not** proof that their original authors have no private verification or that a model failed.

The old `StudyRecord.receipts` member intentionally retains directory-wide paths for backward compatibility. Consumers making evidence/qualification decisions should use the new `StudyRecord.evidence_families[*].receipts` and `evidence_gaps` instead. Unrecognized receipt/verification names are not silently assigned. The `derive_evidence_families()` method consumes an already captured immutable path tuple and never reads source files.

**Verification caveat:** the local synthetic two-core checks use independently reconstructed Python paths and authored temporary trees, not a byte-identical original GitHub checkout. Exact source-tree names and links were checked through the GitHub connector, but original study data/models, release accuracy, PR #23's EXP018 work, and historical raw receipts were not replayed or modified. No new measured speedup is claimed.
