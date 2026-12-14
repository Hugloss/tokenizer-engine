"""EXP035 *candidate only*: C-level intersection on EXP032 compiled evidence.

Reuse the four public frozensets but create one tiny ephemeral intersection
set per Jaccard feature instead of doing Python membership counting. This
file deliberately does not alter the library's existing public methods.
"""
from tokenizer_engine.context_sets import CompiledContextSets
from tokenizer_engine.context_features import ContextPairFeatures


def _jaccard_native(a: frozenset, b: frozenset) -> float:
    if not a and not b:
        return 0.0
    common = len(a & b)
    return common / (len(a) + len(b) - common)


def compare_compiled_native(
    left: CompiledContextSets,
    right: CompiledContextSets,
) -> ContextPairFeatures:
    """Exact nine-feature experimental comparator, with no source rescan."""
    if type(left) is not CompiledContextSets or type(right) is not CompiledContextSets:
        raise TypeError("expected two compiled context-set snapshots")
    a, b = left.source, right.source
    window_diff = abs(a.window_length - b.window_length) / max(
        1, a.window_length, b.window_length
    )
    return ContextPairFeatures(
        whole_jaccard=_jaccard_native(left.full_token_set, right.full_token_set),
        window_jaccard=_jaccard_native(left.window_token_set, right.window_token_set),
        nearest_left_same=float(
            a.left_neighbor is not None and a.left_neighbor == b.left_neighbor
        ),
        nearest_right_same=float(
            a.right_neighbor is not None and a.right_neighbor == b.right_neighbor
        ),
        local_bigram_jaccard=_jaccard_native(
            left.local_bigram_set, right.local_bigram_set
        ),
        local_char_trigram_jaccard=_jaccard_native(
            left.local_char_trigram_set, right.local_char_trigram_set
        ),
        focus_form_same=float(a.focus_casefold == b.focus_casefold),
        relative_window_length_difference=window_diff,
        relative_focus_position_difference=abs(
            a.relative_focus_position - b.relative_focus_position
        ),
    )
