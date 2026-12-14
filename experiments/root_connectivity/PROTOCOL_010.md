# EXP010 — Root connectivity, strict-holdout feasibility and cluster-aware uncertainty

**Pre-execution preregistration.** Proposed on top of `tokenizer-engine` main commit `ab4ba40b7ca1624d95aa626f3f66d37ed07d61e8` (merged compound-lattice PR #6). No original CoDeRooMor dataset bytes, model fits or EXP010 experiment metrics have been examined. The open competing-analysis PR #7 owns EXP009; this experiment changes only `experiments/root_connectivity/` and leaves compound-decoding code untouched.

## Problem

The previously merged real-Swedish research protocol (`experiments/real_swedish/`, historically called EXP008) freezes an independent 65/15/20 *root-family hash* holdout. For a hypothetical word with k independently hashed root families, strict same-split eligibility equals `0.65^k + 0.15^k + 0.20^k`; on independent two-root words it is only 48.5%. Dataset-wide dependent reuse is not independent.

A second issue: treating compounds sharing a held-out root as statistically independent in a word-level bootstrap makes confidence intervals potentially anti-conservative. We need an **observable source-neutral diagnostic**, not another simulated segmentation accuracy claim. Root-family clusters are defined by reviewed shared-root IDs, without appealing to source text or gold test scores.

## Hypotheses, frozen before synthetic controls

1. **Connectivity theorem:** to keep *every* reviewed word while preventing any root family appearing in multiple partitions, each connected component of the bipartite word/root graph must be assigned wholly to one partition. Conversely any partition of complete connected components is root-disjoint and retains every word. Implement and independently test both directions on small graphs.
2. **Feasibility:** a graph containing a single connected component cannot produce **three nonempty strict-root train/validation/test partitions** while keeping all words. Multiple disconnected components may permit a zero-exclusion partition, but an unhashed 65/15/20 target or real labeled minimum support is **not guaranteed**. Report observed component sizes, compound/control composition and resulting partition support; if inadequate, qualify **not evaluable**.
3. **Uncertainty:** for strongly repeated root-family groups, a component-cluster bootstrap can yield a wider interval than an IID word bootstrap. The direction is a testable *synthetic fixture property*, not a theorem that cluster intervals always widen. In a one-component cohort, confidence qualification must fail (rather than reporting a spurious precise 95% interval). Primary output is the number of independent root-connected clusters, a paired word-weighted macro boundary-F1 delta and a reproducible cluster-resampled 95% percentile interval **when at least ten clusters exist**.
4. **No model promotion:** zero actual data rows and zero tokenizer fits in this phase. This experiment neither improves the tokenizer nor establishes real Swedish performance. If source evidence remains unavailable, keep the acquisition gate explicit and do not infer true corpus component counts.

## Frozen synthetic scenarios

- **Separated:** 30 independent root clusters, each containing 3 distinct root identities and 12 distinct authored compound surfaces. Include at least one root-only control per cluster; no root aliases connect clusters.
- **Chain:** 240 distinct root identities linked in a chain by 239 synthetic two-root compounds, with multiple controls. One giant connected component; three-way zero-exclusion partition impossible.
- **Star:** 1 fictional hub root linked to 100 unique leaves, plus controls. One giant connected component.
- **Independent roots:** 100 simplex words with one unique root each, no compound test support.
- **Correlated effects:** 24 independent clusters, 10 fictional compounds per cluster. Assign constructed A-minus-B boundary-F1 differences constant within each cluster, alternating cluster-level outcomes; compare fixed-seed 2,000-repetition word vs component bootstrap on the same 240 words.

All strings and root IDs are authored for this test, not copied from the publisher. Fix `PYTHONHASHSEED=0` and `123`, seed `1010` for component assignment, `1011` for bootstrap. Compute on exactly 2 CPU cores. Any interrupted test/failed experiment must be explicitly retained.

## Required implementations and exact rules

- A public, importable **experiment utility** (not production tokenizer API) to inspect *reviewed* `ReviewedWord` identities. Reuse `experiments/real_swedish/preflight.py` `family_map` for allomorph-equivalent roots and refuse missing/ambiguous/invalid records. Never guess original CSV columns.
- Return immutable root-connected components with **canonical member roots, member word IDs and train/validation/test eligible counts** and explicit refusal reasons.
- A deterministic *exploratory* zero-exclusion component assignment by hashing a versioned sorted canonical component key with SHA256 and fixed 65/15/20 bucket thresholds. All root families in one component go to one bucket; no score-informed reassignment. Report exact word counts, compound/control counts and unqualified cases. **This is not a replacement for the frozen EXP008 root-hash primary test**. Do not select seeds to improve results.
- Reusable `cluster_bootstrap_delta` that accepts already reviewed `AuditedWord` rows, performs `preflight.score` admission on both prediction maps, constructs connected components over all supplied words, retains abstentions as failures, samples **clusters** rather than words, and estimates a word-macro delta using word-count-weighted resampled clusters. Return `None` intervals and reason `too_few_independent_clusters` when <10. Preserve observed delta even when CI is unqualified.
- Independent small-graph brute-force oracle for connectivity and split integrity; negative controls for aliases, homographs, Unicode, duplicate IDs, withheld predictions, rootless words, empty cohorts and single giant component.
- Preserve exact source Git SHAs, source SHA-256 checksums, test invocation, counts, failures/skips, and synthetic-only scope in the final receipt. No model checkpoints, publisher CSV, private corpora or heavy GitHub Actions.

## Acceptance and interpretation

A valid result is a reproducible **feasibility/uncertainty diagnostic**, even if it shows no feasible lossless split or no qualified interval. Report both root-hash and component assignment only as **different estimands**. Never compare their tokenizer scores as though train/test populations were identical. A component split selected using all word/root identities (but **no labels or scores**) is a protocol-defined transductive grouping and should be treated as such. Later real-data use requires exact source hashes, rights review, reviewed root identities, split isolation and pre-fit freezing.

Reference dependencies: merged real-Swedish EXP008 preflight `b6700f80c3c20ead078dcdbd9d6817ae31dfc7d2`; independent compound lattice EXP008 `ab4ba40b7ca1624d95aa626f3f66d37ed07d61e8`. Two previous studies both used label EXP008; keep their immutable results and identify them by **directory and Git commit**, not just the number. This EXP010 uses a unique new identifier.
