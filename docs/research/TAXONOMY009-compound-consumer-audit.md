# TAXONOMY009 — Compound consumer source audit
2026-12-18. Inspected exact commit db79e14212192f3acdb493cc81f0bd133ac2f590, src/tokenizer_engine/compounds.py blob e8cd302c06a05907dfda2910c6a80a129a260f49 and pyproject.toml blob 88d917ac7b724b81817756298f9522e4e259adb5. No runtime tests executed.

CompoundTokenizer accepts Mapping[str,float] positive finite relative weights, not probabilities or corpus counts. It rejects whitespace, invalid UTF-8, and words outside configured length limits. Defaults: min lexeme length 2, max word length 128, max parts 4; analyze top_k 1–16. Optional linking transformations are hypotheses, not dictionary truth. The trie and additive lattice DP already implement reversible candidates. lexeme_log_weights exposes optional cached log1p weights. Package has no mandatory dependencies; torch is optional.

## Projection boundary
A domain-side adapter may project admitted single-word lexical labels into caller-owned weights; preserve multiword labels, rejected forms, concept IDs, source lineage and semantic relations separately. Never silently split a multiword label into gold components or use taxonomy label multiplicity as observed frequency. Compare uniform weights, independently sourced frequency weights and lineage-aware weights at matched coverage. Preserve ambiguous labels as separate concept assertions even when the compound mapping has one surface key. Do not normalize original input bytes destructively. No RDF dependency in core; no network, source registry or acquisition credentials. Use existing public analyzer, not a second trie or segmentation algorithm.

## Proposed acceptance cases
Reject nonfinite/nonpositive weights, whitespace labels and invalid Unicode before constructing mapping; account for exclusions rather than silently losing coverage. Test duplicate surface across concept IDs, copied lineage, multiword labels, short labels, unknown input, linker candidates, deterministic ordering and exact byte reconstruction. Evaluate held-out compound families with independent gold; report candidate recall and top-1 separately. No source-specific acquisition logic or classification rules. Keep default behavior unchanged.

## Status
Source inspection only; no implementation, tests, downloads, rights approval or accuracy gains. data-index #450 and data-acquisition #565 remain canonical owners; no change to their catalogs or preflight. Next execute focused existing compound tests and synthetic projection comparisons before proposing a new adapter.
