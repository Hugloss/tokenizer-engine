# Post-merge research inventory qualification — 2026-12-14

**Source state:** `baf1f2be21153a2bcd897c0f64c3f1cc9b6c7d34`. Documentation/inventory maintenance only; no experiment, model, scoring algorithm or historical receipt will be modified.

## Verified gap

The source-driven `tools/research_ledger.py` requires numbered `PROTOCOL_###.md` / `RESULTS_###.md` paths. Merged `experiments/context_reuse` owns the original **unversioned** `PROTOCOL.md`, `RESULTS.md` and `receipt.json`; forcing a numeric alias or renaming/copying the original evidence would invent historical identity. Merged `experiments/source_only_lexical` has numbered EXP022 evidence but lacks a review entry, as does the unversioned context benchmark. Current source tree contains 25 primary study directories, but `docs/RESEARCH_REVIEW.json` reviews 23.

## Scope and acceptance

- Add a **directory-scoped, explicit exception** for exactly `experiments/context_reuse`. Its display study identity stays `context_reuse`, not a fabricated EXP number. Use original `PROTOCOL.md` and `RESULTS.md`, attribute original `receipt.json` only to this family, and do not infer nonexistent verification files.
- Keep existing numbered and WSD-named identity rules unchanged for **every other directory**; another unrelated `PROTOCOL.md` must still fail closed. Reject mixed numbered/unversioned identities and missing protocol/duplicate evidence instead of guessing.
- Add explicit `tests/test_context_reuse.py` and `tests/test_lexical_source.py` package test fallbacks so the test planner does not silently omit public API suites.
- Add curated, source-linked completed-research reviews for `context_reuse` and `source_only_lexical`. Preserve the synthetic-only limits, cold construction regression for context, and full cold-start build+rerank measurements for EXP022. Nothing is promoted as a language model.
- Refresh the atlas count to 25 primary studies plus the unchanged two secondary/component families (27 total), **only after running the real inventory**. Keep the existing EXP021 negative evidence and any other merged main changes intact.
- Test on a clean checkout: explicit unnumbered family, byte-path receipts, ambiguity rejection, missing verification gap, exact number of discovered reviewed studies; include original research-ledger and verification-planner unit tests. Run `--require-reviewed` with expected success. No heavyweight model fits or hosted training.

This is not a new experiment or a new numerical benchmark. It is a reproducible catalog correctness repair. Concurrent WSD004 PR #32 changes separate files and remains untouched.
