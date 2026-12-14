"""Opt-in immutable set evidence for repeated contextual-sense comparisons (EXP032).

This is contextual *feature* reuse, not a learned tokenizer or a WSD model.
The source PreparedMentionContext and its Unicode/UTF-8 offsets are retained.
All four compiled sets are public and immutable. No global cache or document
rescan is introduced; one-off consumers should use compare_prepared_contexts.
"""

from dataclasses import dataclass

from .context_features import (
    ContextPairFeatures,
    PreparedMentionContext,
)


@dataclass(frozen=True, slots=True)
class CompiledContextSets:
    """Explicit, source-bound context evidence for any number of pair consumers.

    The caller owns `source`; its original SHA256 and surface offsets remain
    accessible. These sets have *no* verified publisher-rights or annotation
    provenance beyond that source snapshot. They are built on demand.
    """

    source: PreparedMentionContext
    full_token_set: frozenset[str]
    window_token_set: frozenset[str]
    local_bigram_set: frozenset[tuple[str, str]]
    local_char_trigram_set: frozenset[str]


def compile_context_sets(source: PreparedMentionContext) -> CompiledContextSets:
    """Derive four immutable sets *once* from an already prepared mention.

    Duplicates are deliberately removed, exactly as with the original Jaccard
    implementation. No text is re-read and there is no hidden memoization.
    """
    if type(source) is not PreparedMentionContext:
        raise TypeError("context-set compilation requires a prepared mention")
    return CompiledContextSets(
        source=source,
        full_token_set=frozenset(source.full_tokens),
        window_token_set=frozenset(source.window_tokens),
        local_bigram_set=frozenset(source.local_bigrams),
        local_char_trigram_set=frozenset(source.local_char_trigrams),
    )


def _jaccard_sets(left: frozenset, right: frozenset) -> float:
    # EXP036: retain the four explicitly compiled source sets, but count the
    # intersection via native set arithmetic instead of a Python generator.
    # This allocates one short-lived intersection per Jaccard feature; tests
    # preserve exact output parity. Compilation still regresses for one-off
    # comparisons, so the public API must remain opt-in.
    if not left and not right:
        return 0.0
    intersection = len(left & right)
    return intersection / (len(left) + len(right) - intersection)


def compare_compiled_contexts(
    left: CompiledContextSets,
    right: CompiledContextSets,
) -> ContextPairFeatures:
    """Return all nine original features without rescanning source text.

    The four source-derived frozensets are reused. The native intersection
    creates one short-lived temporary set per Jaccard feature, but never
    rebuilds the expensive stored feature sets from their source tuples.
    The vector matches compare_prepared_contexts() exactly. No semantic
    prediction is made.
    """
    if type(left) is not CompiledContextSets or type(right) is not CompiledContextSets:
        raise TypeError("pair comparison requires compiled context sets")
    a, b = left.source, right.source
    window_diff = abs(a.window_length - b.window_length) / max(
        1, a.window_length, b.window_length
    )
    return ContextPairFeatures(
        whole_jaccard=_jaccard_sets(left.full_token_set, right.full_token_set),
        window_jaccard=_jaccard_sets(left.window_token_set, right.window_token_set),
        nearest_left_same=float(
            a.left_neighbor is not None and a.left_neighbor == b.left_neighbor
        ),
        nearest_right_same=float(
            a.right_neighbor is not None and a.right_neighbor == b.right_neighbor
        ),
        local_bigram_jaccard=_jaccard_sets(left.local_bigram_set, right.local_bigram_set),
        local_char_trigram_jaccard=_jaccard_sets(
            left.local_char_trigram_set, right.local_char_trigram_set
        ),
        focus_form_same=float(a.focus_casefold == b.focus_casefold),
        relative_window_length_difference=window_diff,
        relative_focus_position_difference=abs(
            a.relative_focus_position - b.relative_focus_position
        ),
    )
