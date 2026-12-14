# EXP050 — Connected-root-group, strict-disjoint Swedish compound evaluation split

## Frozen preregistration — source-neutral only

Preregistered on 2026-12-14 BEFORE implementation, fixtures, and measured original comparisons. Base: public `Hugloss/tokenizer-engine` at `3d813620c10a06d92f3c8e87422bb653d5f7a949`.
EXP008's existing `certify()` uses SHA256 65%/15%/20% **per reviewed canonical root** and excludes a compound if its two or more roots hash to different partitions. The analytical independent-family exclusion probabilities were already established in EXP008: **51.5% for k=2, 71.4% for k=3**. Do not edit that historical algorithm, protocol or receipts.

## Hypothesis

A root-family co-occurrence graph has vertices = explicitly reviewed canonical root families (after ONLY human-reviewed `ReviewedAlias` equivalences), and edges connecting canonical roots within the same unambiguous reviewed word. Assign the **whole connected component** to one fixed cohort via a new frozen SHA256 salt. This makes all roots from each retained word share one cohort by construction; no additional cross-bucket-root exclusions are needed. This is structural split construction, not a model-quality or tokenizer speed experiment.

The important adversarial risk is a **giant component**: many common roots can connect most original words, yielding invalid train/validation/test support. Never describe retention alone as a valid evaluation.

## Frozen design

- Add a separate source-neutral experimental module `experiments/root_component_split/component_split.py`, not a production tokenizer or CoDeRooMor CSV reader. Reuse existing EXP008 `ReviewedWord`, `ReviewedAlias`, `AuditedWord`, `SplitAudit`, `family_map()`, `certify_training_teacher_ids()` and `certify_shared_text_exposure()` compatibility. Do not copy parser/data rights from a publisher.
- Source records are immutable tuple inputs, validated for unique source IDs, NFC root identities/aliases, valid Unicode scalars, strict original internal integer boundaries, exact formation and duplicate-surface analysis. Exclude ambiguous duplicate readings, missing roots, malformed compound/root formation and normalization variants with **the same named reasons as EXP008**. Incorrect input types and invalid codepoints fail closed.
- The graph connects **only eligible, unambiguous reviewed rows**, never inferred fuzzy roots or excluded ambiguous analyses. Transitive union-find representative is the **lexicographically least canonical root** so word-order permutations do not move a component. An external alias must be explicitly reviewed and associated with real root IDs.
- The entire connected component is assigned with the fixed frozen hash salt `EXP050-connected-root-components-v1|` and exact prior 65%/15%/20% threshold; do not retune the salt or thresholds after seeing results.
- Expose public immutable `RootComponentEvidence` records (representative ID, canonical roots, original word IDs, assigned cohort) and `RootComponentPlan` containing the complete original-compatible `SplitAudit`, excluded rows, cohort counts, maximum component share and a giant warning. No hidden global cache or another source-file read.
- **Qualification** requires the original EXP008 minimum independent test compound and root-control thresholds, positive train and validation compound support, zero root-family overlap and largest connected component covering **no more than 50% of eligible unique word surfaces**. Giant >50% is an explicit fail-closed guard even if the remaining test cohort has enough counts. The fixture-specific frozen thresholds below are **min 25 test compounds and min 10 test root controls**, chosen before any results.
- Do not use any test annotations for model fitting or model selection. Constructing the graph does inspect the entire set of **source-level reviewed root labels** before splitting, as other group-split procedures do; explicitly label this transductive *partition construction*. It is not a train-only learned tokenizer, not proof of unseen morphological meaning and cannot establish realistic test distribution by itself.
- A connected root component cannot be split without violating the strict zero-overlap constraint. If the graph is giant, report the failure rather than hand-moving roots between cohorts or hiding support loss.

## Frozen authored comparison arms (newly generated, NOT CoDeRooMor)

Use `experiments/root_component_split/fixture.py` with these exact deterministic rules (no randomness or real texts):
1. `isolated_pairs`: 240 unique fictional compound surfaces (each two distinct never-reused canonical root IDs, surface components `ka{n:04d}xy` and `be{n:04d}ry`, boundary at length of the first surface) plus 120 unique fictional unsegmented root-control surfaces `root{n:04d}xx`. Every row has distinct source ID and explicit roots. Exactly **360** original source rows, 240 compounds and 120 root controls, 600 distinct canonical root families. No real Swedish annotation claim.
2. `giant_chain`: 240 unique fictional compound surfaces each connecting consecutive canonical root IDs `chain{n:04d}` and `chain{n+1:04d}`; plus the same 120 isolated root controls with distinct IDs. All 240 compounds connect transitively into ONE component, which holds 240/360 = **66.67%** of eligible surfaces. Expected giant warning/fail irrespective of bucket placement. This arm exists to prevent a false '100% retained = qualified' claim.
3. Independent negative controls: contradictory duplicate surface annotations, no roots, aliases linking a repeated root family, non-NFC variants, UTF-8/combining-mark boundary invalidity, duplicated IDs, order-permutation invariance, malformed formation and incomplete teacher/test exposure. These must not be silently promoted to held-out gold.

For the two frozen arms, compare the **exact prior EXP008 `certify()`** to the new component-level method on the **same 360 rows** with `min_compounds=25, min_controls=10`, recording all source counts, cohort counts, exclusions by reason, unique components, held-out support, largest component size, root overlap, strict qualification and original manifest digest. No training, tokenizer fit, added source labels, timing medians or local production model.

## Decision rule

Accept as a **separate opt-in source-neutral evaluation-plan API** only if:
(a) no root ever appears across cohorts, no source/surface leak, all source IDs are accounted for, input manifest and Unicode boundary identity match EXP008; 
(b) `isolated_pairs` retains **all 360 coherent unique authored words**, has qualified test compounds >=25 and controls >=10, and old EXP008 partition demonstrably drops cross-bucket compound rows;
(c) `giant_chain` is never qualified and publicly reports its >50% giant component; 
(d) all independent adversarial tests and original EXP008 tests pass in exact checkout.

Do **not** make EXP008's former hash scheme a default rewrite. Do not advertise a new tokenizer-model improvement, real Swedish gold boundary accuracy or general segmentation throughput. Leave unsuccessful outcomes and fixtures archived with source SHA and independent verifier.

## Source and rights

CoDeRooMor original CSVs, headers and authorized rights have **NOT** been qualified in data-index #446 and data-acquisition #562. No original publisher bytes, private learning bank records or raw model checkpoints may enter this repo, GH Actions, or report. This toy mathematical feasibility study can finish without touching those gates. Use only a brief branch-scoped exact-checkout check, then delete its workflow.
