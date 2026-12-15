# EXP054 — Context-anchored variant lexical retrieval diagnostic

Preregistered 2026-12-15 before code, fixture or measurement. Base main b3fd3d3bd4bb049e9d7839b87be55b902e41e9f3. No modification to EXP051–053 or private classification code.

## Purpose

Measure whether spelling candidate evidence aids a *task-neutral document retrieval* score on authored activity/parts class probes when combined with exact context. This is not a fitted classifier, actual SNI taxonomy, proprietary catalog, pronunciation model, calibration or real-world accuracy estimate.

Expose a reusable immutable-in-practice vocabulary index from caller-supplied token sequences; each token explicitly belongs to one of two namespaces: NFC+casefolded natural word or original literal identifier. The caller must determine token boundaries and namespace; no scanner, entity resolver or inference of identifier roles. Literal tokens are exact, case-sensitive, never expanded. Original query tokens retained. Fit DF only on TRAIN documents, once per distinct typed term per document, smoothed nonnegative IDF log((N+1)/(df+1)). Keep independent namespaces, limit documents/token/vocabulary sizes, expose prepared query evidence, prepared document term sets and scores. No labels or corpus in package. Build word-only SpellingVariantIndex from TRAIN vocabulary with caller-supplied key builder (experiment uses unchanged EXP053). Use it only on OOV natural tokens. If candidate output truncated, suppress that entire variant group; no fuzzy-to-fuzzy transitivity. Exact natural terms never expand. A source may contribute at most one weak target per compared document, target at most once, excluding already exact-matched targets. Deterministic greedy candidate assignment by ascending channel priority, descending target IDF, then canonical source and target; no optimal bipartite claim. Precompute query candidates once for scoring across documents. Weak contribution = 0.5 × target IDF (not a probability or learned weight).

## Frozen comparison

- **exact**: sum IDF for exact typed intersections only.
- **ungated**: exact + weak contributions with no required anchor.
- **contextual**: exact + weak contributions ONLY if this particular compared TRAIN document already has strictly positive exact IDF overlap. Common terms with IDF zero cannot authorize weak matches.
- Classification-like probe uses the maximum score over TRAIN documents for each fictitious class label. Return top label only for positive unique maximum; ties/zero abstain. Both labels and class aggregation belong to experiment code only. No calibration, no tuning of 0.5 or thresholds, no later reclassification of errors.

Freeze a fresh authored fixture of training descriptions from two artificial domains (activity/parts) with disjoint held-out IDs and token sequences and multiple labels per domain. Include matched contextual spelling variants, canonical names, unsupported variants, exact homophones, ambiguous unknowns, no-context variants, protected technical IDs/units and conflicting identifier/word context. Tokens and types are author annotations (not observed automatic tokenization), and test labels deliberately rule-co-designed rather than independent gold. Vocabulary/DF fit each domain from its TRAIN only; assert no test ID/group/sequence overlap and labels supported by train. Record predictions, exact and variant contribution evidence, exact accuracy (including abstentions), answerable top1 and coverage, macro top1, abstention correctness, per-phenomenon errors, pairwise changes. Carry all failures, including potentially overconfident ungated or contextual predictions. No cross-cohort pooling, log loss or speed claim.

## Replay

Run focused tests at both hash seeds 0/123, two logical CPUs, two numerical threads, no Torch or hosted CI. Record measured Git blob/sha256 pins and receipt hashes, original comparator preserved, full source/test scope disclosed. No private data.
