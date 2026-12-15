# WORD001 — Profile-bound prepared word evidence (pre-implementation protocol)

**Baseline:** tokenizer-engine main `fcd74f4a1faaf1e3f170ae0a7effa4821da518eb`, December 15, 2026.
The public `word_commonness` method accepts a prepared word set from a
different fitted corpus when both profiles use the same casefold policy.
The second profile then supplies incompatible IDF weights. The default repr
of immutable `PreparedWords` and `WordCommonnessProfile` also prints
sensitive caller vocabulary and frequency maps.

## Scope / negative controls

Keep training-only single-pass TF/DF semantics, previous public benchmark
predictions, source text, compound/sense systems and existing consumers
unchanged. Add an opaque *instance* identity per fit, stamped into prepared
word sets. Reject cross-profile comparisons even if the casefold policy agrees.
Do not expose a fingerprint or hash of private training text. Disable default
dataclass repr for lexical sets and profiles; explicit privacy controls remain
the private caller's responsibility. The API still allows an externally
constructed `PreparedWords` for compatibility, but it is not valid for
profile scoring without the stamp.

Predeclared tests: same-profile unchanged (uniform/IDF), differing
same-casefold profiles rejected, differing casefold rejected, no private text
in repr, and identical score of the earlier frozen 16/24 authored SNI/parts
benchmark. Preserve negative results and no real-model accuracy claim.

No hosted CI, external corpora, source IDs, classifier heads or trained
weights. This is a correctness/privacy hardening exercise, **not** a
speedup or measured classification accuracy improvement.
