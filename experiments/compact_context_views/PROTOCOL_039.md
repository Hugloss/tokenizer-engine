# EXP039 — Compact source-bound context comparisons without full token copies

**Preregistered before implementation or measurement.** Frozen main source
`3af075605244a93d1dfdce8e7aab855af235bef9`. This study reuses the
existing EXP037 `compile_mention_source()` and EXP036 compiled context
comparison, without modifying original WSD006/EXP032/EXP036/EXP037
implementation, models or evidence.

## Hypothesis

EXP037's indexed mention preparation avoids repeated document-word traversals,
but the exact historical `PreparedMentionContext.full_tokens` tuple must still
copy almost every source word for each mention, and EXP032 subsequently builds
a new full-token frozenset for each mention. For an explicit **feature-only**
consumer requesting WSD006's original nine `ContextPairFeatures`, this
source-derived duplication is unnecessary.

Introduce separate opt-in, standard-library
`compile_compact_context_source(CompiledMentionSource)`,
`CompactContextSource.prepare(mention)` -> `CompactMentionEvidence`,
and `compare_compact_contexts(left, right)`. Build one immutable source
term-frequency inventory from EXP037's *already casefolded original tokens*.
For each exact Unicode annotation, keep original source-bound SHA, codepoint
and UTF-8 byte coordinates, independent left/right windows, bigrams,
character trigrams, and **only the vocabulary terms entirely excluded** by
the annotation. For every whole-source Jaccard, derive the exact set
cardinalities from `global_terms - excluded_whole_terms`, rather than
constructing `full_tokens` or copying a per-mention full set. Every pair
must return the exact existing nine named floats, including cross-document
pairs and empty/overlapping spans.

The new compact evidence deliberately does **not** masquerade as
`PreparedMentionContext`. An explicit `materialize()` must reconstruct
that historical full object on demand using EXP037's index. All caches
are caller-owned, source-local and immutable; no cross-process or
cross-request hidden cache, inferred sense identity or auto-admission.
Source compiler must not traverse `ContextDocument.words` again, and
`prepare`/compare must avoid a second original source traversal.

## Frozen correctness cohorts

1. **Same document batch:** reuse EXP037's deterministic 768-clause
   fictional source with 2,112 original words and select 128 occurrences
   of `bilade`; pair mentions with deterministic rotated partners
   (256 total named nine-feature predictions). Compare full historical
   `compile_mention_source().prepare` + `compile_context_sets` +
   `compare_compiled_contexts` against new compact source and views.
2. **Cross-document batch:** two independently authored variations of the
   768-clause source (alter original document words but preserve exact
   annotation count). 128 mentions per source, 256 deterministic
   cross-source pairs. Compare same exact original nine features.
3. **Cold one pair:** one document, two source annotations, original direct
   `prepare_mention_context + compare_prepared_contexts` versus new
   compile/index/compact/prepare/compare; retain negative initialization
   result, never use as a favorable denominator.

Independent correctness tests must cover one-off unique excluded terms
(whose source frequency becomes zero), globally repeated focus words,
overlapping multiword/punctuation annotations, empty after-exclusion
contexts, NUL, emoji, combining marks, casefold expansion, surrogate
rejection, stale/mismatched text spans, strict type admission, and exact
`materialize()` public dataclass equality. Verify all **nine** exact
component float values per pair; do not compare only summary checksums.
The original legacy feature and context APIs stay byte-identical.
Test against source data that fails on a second `document.words` iteration.

## Performance protocol

Run on exact GitHub checkout under Python 3.11, **two pinned CPU cores**,
two separate `PYTHONHASHSEED=0,123` jobs. Seven alternating pairs per
scenario, 3 untimed warm-ups. Preserve all original per-arm ns observations:
**2 seeds × 3 scenarios × 2 arms × 7 rounds = 84** individual timings.
Count cold compile + preparation + all pair comparisons in each primary
batch arm (both start with an already parsed ContextDocument). The
cross-document arm must pay for compiling two source indexes. Record a
separate warm-many arm **only if preregistered as amendment before execution**.
For both cold batch arms, accept explicit opt-in feature comparison if
candidate gets >=1.05× and all nine-feature public outputs are exact in
both seeded jobs. Do not promote the legacy default automatically.

Archive exact authored fixture and source SHA256, selected mention identities,
all raw timings, cross- and same-document outputs, byte offsets,
callback/source traversal checks, negative cold-one result and incomplete
attempts. Independent audit must reconstruct all medians, provenance and
acceptance, reject altered original timing samples, and preserve failures.

## Limitations

This is end-to-end **context feature construction and pair comparison** on
synthetic authored source, excluding ContextDocument parsing, training and
true sense prediction. No claim is made for real Swedish WSD accuracy,
new compound boundaries, source publisher rights, production heap/RSS,
pretrained BPE/Unigram, causal language-model bits-per-byte or vLLM
throughput. The public feature shape is retained, whereas internal compact
evidence intentionally differs from the original full-snapshot shape.
