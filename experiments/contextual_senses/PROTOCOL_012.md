# EXP012 — Sentence-context senses and selective paraphrase expansion (frozen pre-implementation)

**Status at freeze:** protocol and authored fixture only; no model fits, results, published weights, or claims of real Swedish accuracy.

## Objective

Distinguish two meanings of the *same verb form* `bilade` in Swedish sentences: **car travel** vs **demolition/chiselling**. Unlike compound-token accuracy, this is a per-occurrence contextual word-sense decision with optional, form-specific paraphrase. Preserve unchanged original text, exact character offsets, all candidate senses, evidence and explicit abstentions. Never overwrite the original with a guessed lemma or synonym.

The difficult controls are (a) `upp` with BOTH senses, (b) distant words about travel or renovation that must not decide the target verb, (c) two `bilade` occurrences with **different senses in one sentence**, and (d) missing context for which forced expansion is unsafe.

## Frozen authored fixture

`fixture.py` has 8 **development**, 8 **validation** and 22 **test** sentences, with per-mention labels `travel`, `demolition`, or `ambiguous` (where the evidence is insufficient to safely paraphrase). The two original contrasting user examples inspired the fixture; subsequent variants were independently authored as controlled diagnostics. No outside text dataset or model weights were imported. Each sentence is its own item; there are no independent publisher sources and lexical cues recur across cohorts. Case IDs, text, per-occurrence labels, split and source-file identity must remain fixed after the baseline is implemented. No fit or threshold selection using the test group.

## Fixed comparison before implementation

1. **Majority**: always choose travel, even when the sentence is ambiguous (unsafe negative control).
2. **Global keyword**: on the entire sentence, prefer demolition if it contains `golv`, `betong`, `vägg`, `källare`, `renover`, else travel if it contains `till`, `Europa`, `Danmark`, `Norrland`, else abstain. Same result for all occurrences, illustrating context leakage.
3. **Hybrid selective**: collect evidence from two separately named heuristic providers: local surface-relation cues (prepositional destination vs adjacent demolition object) and supporting lexical cues, scoped per occurrence. Feed public, task-neutral `tokenizer_engine.sense_fusion` API. Per-provider score capped at **3.0**, highest contribution per source and sense retained. Choose the top sense only with score at least **2.0**, margin to runner-up at least **1.0**, and at least **two contributing sources**; otherwise abstain. These source signals are correlated heuristics, **not independent calibrated likelihoods**. If the context has conflicting strong evidence, abstain.

No other thresholds or baselines can be selected on the test group. No pretrained contextual model is claimed in this study. Future Sparv/POS/dependency/WSD providers must pass scored evidence explicitly, with provenance and licensed assets managed by a consumer.

## Scoring and controls

For each mention, retain: sentence ID, exact original span, gold sense, model choice, abstention/reason, alternative scores, evidence sources, optional textual expansion. Aggregate by split and arm:
- correct `travel` / `demolition` choices,
- correctly abstained `ambiguous` cases,
- incorrect forced expansions (including `ambiguous`),
- abstention count / coverage,
- resolved-sense accuracy conditional on a non-abstained prediction,
- overall exact decision including `ambiguous` as abstain,
- full original-text preservation and rendered expansion offset checks.

The whole-text baseline is deliberately unfair for double-occurrence sentences; its failure is the point of that negative control. No confidence calibration, tokenization speedup, causal language-model improvement, morphology evaluation, or real-world Swedish generalization is claimed.

Use 2 CPU cores and numerical threads <=2 for consistency. Standard-library-only tests and benchmark, no hosted CI training. Preserve full unselected, ambiguous and incorrect results. Record source/ref identities and deterministic JSON results plus an auditor.

## Future architecture, not claimed in EXP012

A real system could supply **distinct** optional providers for POS/dependency arcs, SALDO/Sparv lexical senses, compound alternatives, semantic similarity and a trained contextual encoder. The fusion API must expose evidence and abstention rather than hide these in a single model. Learn the expansion policy using disjoint, independently annotated context data and test on document/sense/source-disjoint splits; compare no-expansion, unconditional expansion and selective expansion with meaning-specific synonym precision. Only verified public/licensed resources may be incorporated.
