# Research evidence inventory — scope and non-promotion rules

**Initial design committed before implementation and sweep.** This is a repository-development artifact, not a new experiment or a tokenizer accuracy result. Base: merged `tokenizer-engine` main at `ecd53ef43e9727727559aab0c52de563c607e07a`.

## Problem
The project has independent research histories where EXP008, EXP010 and EXP011 were each used for **different** studies. Their immutable source commits and receipts must remain unchanged, but reviewers should not infer that numeric identifiers uniquely identify an experiment. A second issue is that many experiments have same-named `test_audit.py` modules; discovering them together can import the wrong module and misreport test qualification.

## Planned changes
1. Add a standard-library `tools/research_ledger.py` that reads only local repository tree metadata and optional curated **research-outcome classification**, not original data. Stable identity is the **exact experiment directory path**. Discover protocol/result/verification/receipt/test artifact locations from files; report missing archived originals, duplicate numeric IDs, and new as-yet-unreviewed directories. No hidden persistent index; expose these methods publicly for other tools.
2. Add `tools/verify_experiments.py` to enumerate runnable suites, produce inspectable per-suite commands and launch each selected experiment in an **isolated subprocess** with the correct experiment-first Python import path and two-core policy. It must not import or fit research models during inventory. Zero tests, timeouts, import errors and skips are not counted as passes. No GitHub Actions required.
3. Add a curated **review/claim status** document linking historical directories to their frozen results and negative evidence. Numeric collisions are documented, **not renumbered**. Distinguish tested mathematics, synthetic engineering, source-readiness preflight, and genuinely rights-verified real-Swedish results (not yet obtained).
4. Regression tests must use an authored temporary-tree fixture to verify duplicate-ID reporting, case-sensitive paths, missing raw archives, provenance references, path admission, and subprocess command isolation. File ownership remains `tokenizer-engine` for methods, `data-index` for source catalog, `data-acquisition` for verified originals.

## Boundaries
- Do **not** rewrite historical protocol/result/receipt source hashes or turn negative findings positive.
- Do **not** change open PR #13 hybrid tokenizer, #15 compound routing or concurrently evolving WSD modules.
- Do **not** copy CoDeRooMor original CSV, model weights, training annotations, proprietary text, or source-index catalogs here.
- Counts emitted by inventory are derived, not manually maintained duplicate claims.
- The derived inventory is a verification/navigation tool, **not** evidence that each source's original publication rights or tokenizer quality are qualified.

**Acceptance:** isolated tests and deterministic repeated inventory on a frozen local fixture, correct current-main study discovery, explicit frozen evidence gaps, no heavy model training, no contradictory performance claims. Merge if verified and nonconflicting.
