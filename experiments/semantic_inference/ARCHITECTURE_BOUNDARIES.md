# SEM005 architecture boundaries

Reviewed base `29e67a8e5a05f0bbc8752497099277d8148f1832`: `src/tokenizer_engine/compound_snapshot.py`, `src/tokenizer_engine/context_features.py`. README and pyproject reviewed on main.

- Reuse CompoundTokenizer and prepare_compound for lexical hypotheses; retain safe fallback, abstention and alternatives. Do not equate suggested segmentation with contextual truth.
- PreparedMentionContext is mention-specific: it excludes the focus, uses exact original offsets, and has a frozen symmetric nine-feature contract. Do not substitute it for directional whole-sentence evidence or alter historical WSD semantics.
- Experimental surface_tokens uses NFC then casefold and regex; it is lossy and cannot supply original offsets or replace the reversible codec. Keep separate until compatibility is demonstrated.
- multiset_coverage is mathematical evidence only; supplied components retain identity. Do not infer semantic equivalence from overlap.
- Keep publisher ingestion, split policy, gold labels, fitting and evaluation in experiments; no production dependency on experiments. Classification-engine owns domain-specific prediction, EvalShot owns independent model comparison. These cross-repository boundaries are proposed, not audited in downstream source.

Next: inspect compounds and sense_router contracts before writing adapters; test abstention, original offsets, normalization differences, and oracle versus automatic evidence separately. Preserve frozen baseline results. No public API promotion or accuracy claim in this review.
