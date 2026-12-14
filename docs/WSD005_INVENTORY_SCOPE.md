# WSD005 source readiness — post-merge inventory qualification

Pre-change source: `378c7f848b54ca639a83230c4af18945beca6134`. This is a **catalog-only** update. It does not refit a tokenizer, re-evaluate SweWiC, rewrite any original publisher-source file, or modify WSD005's model-free result.

## Source result versus prediction result
The frozen WSD005 primary protocol is `experiments/swewic_evaluation/PROTOCOL_WSD005.md`. The real source audit was published under an **explicitly source-scoped** name, `RESULTS_SOURCE_WSD005.md`, not the canonical `RESULTS_WSD005.md`: it verified original publisher bytes, schema, rights information, leakage diagnostics and source-derived usable cohorts. **There are no learned Swedish semantic predictions in WSD005.**

Preserve the protocol as the primary research identity. Curate WSD005 as `source_preflight_only` with its exact original protocol evidence. Expose `RESULTS_SOURCE_WSD005.md` prominently in the atlas, but do not forge/rename a primary result merely to make the scanner call it a completed WSD model. The real source is CC BY-SA 4.0 for full corpus, with no sentence bytes committed here.

## Scope
- Add `experiments/swewic_evaluation` to directory-keyed `RESEARCH_REVIEW.json` as source preflight (Level 1), including 4,486/500/1,000 observed rows; one dev:test duplicate `dev:4`/`test:455`; 999 exact-pair-clean / 997 router-eligible-clean test cases; 47 nonrouter occurrences across train/test; no model accuracy results.
- Expose the public `tests/test_context_pair.py` via explicit `PACKAGE_TEST_FALLBACK` so both source-audit experiment tests and public API tests are discoverable from the same existing file scan. Register `audit_receipt.py` as an explicit audit-file name in the already-scanned tool inventory; never call a test suite via a fuzzy guessed filename.
- Refresh the atlas count to **27 study directories / 29 evidence families**, including the previous WSD001 secondary and WSD003:LOOKUP. Keep the unnumbered context-study exception and the WSD004 ordinary-case regression.
- Add a negative control proving source-only WSD005 results do not silently count as a completed semantic study, and old numbered result matching rules remain strict.
- Qualify with GitHub source checkout, two CPU cores, zero unreviewed studies, and both local and public suites **actually run**. Use short temporary CI and remove it after completion. Preserve all unsuccessful attempts.

No WSD accuracy gain, LLM compression, real Swedish source redistribution, or model promotion is claimed.
