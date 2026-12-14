"""Reusable, immutable and byte-exact context features for pairwise comparisons.

This task-neutral module contains NO Swedish lexicon, trained model, gold
sense labels, network access, source download or global feature cache.

Consumers prepare each document+annotated mention ONCE and explicitly pass
the resulting public snapshot to any number of pair comparisons. No source
text scan occurs in compare_prepared_contexts().
"""
from dataclasses import dataclass

from .sense_fusion import TextSpan
from .sense_router import ContextDocument


def _jaccard(left: tuple, right: tuple) -> float:
    a, b = set(left), set(right)
    if not a and not b:
        return 0.0  # no positive evidence from two empty contexts
    return len(a & b) / len(a | b)


def _bigrams(tokens: tuple[str, ...]) -> tuple[tuple[str, str], ...]:
    return tuple(zip(tokens, tokens[1:]))


def _chargrams(tokens: tuple[str, ...]) -> tuple[str, ...]:
    # Morphological evidence from CONTEXT WORDS ONLY, never the focused word.
    return tuple(
        padded[start:start+3]
        for word in tokens
        for padded in ("^" + word + "$",)
        for start in range(max(0, len(padded)-2))
    )


@dataclass(frozen=True, slots=True)
class PreparedMentionContext:
    """Explicit source-bound, caller-retained derived context evidence.

    Unicode coordinates are codepoint offsets, NOT byte offsets. The byte
    coordinates are derived from the exact original ContextDocument.
    Word spans overlapping the annotated focus are EXCLUDED, including
    unusual multiword and punctuation-containing publisher spans.
    """
    document_sha256: str
    word: str
    start: int
    end: int
    byte_start: int
    byte_end: int
    focus_casefold: str
    full_tokens: tuple[str, ...]
    window_tokens: tuple[str, ...]
    left_tokens: tuple[str, ...]
    right_tokens: tuple[str, ...]
    local_bigrams: tuple[tuple[str, str], ...]
    local_char_trigrams: tuple[str, ...]
    left_neighbor: str | None
    right_neighbor: str | None
    relative_focus_position: float

    @property
    def window_length(self) -> int:
        return len(self.window_tokens)


@dataclass(frozen=True, slots=True)
class ContextPairFeatures:
    """Named nine-element symmetric vector, reusable by any downstream fit."""
    whole_jaccard: float
    window_jaccard: float
    nearest_left_same: float
    nearest_right_same: float
    local_bigram_jaccard: float
    local_char_trigram_jaccard: float
    focus_form_same: float
    relative_window_length_difference: float
    relative_focus_position_difference: float

    @property
    def vector(self) -> tuple[float, ...]:
        """Public, stable feature order shared with WSD006's frozen protocol."""
        return (self.whole_jaccard, self.window_jaccard,
                self.nearest_left_same, self.nearest_right_same,
                self.local_bigram_jaccard, self.local_char_trigram_jaccard,
                self.focus_form_same, self.relative_window_length_difference,
                self.relative_focus_position_difference)


def prepare_mention_context(document: ContextDocument,
                            mention: TextSpan) -> PreparedMentionContext:
    """Derive features once from already-extracted original word spans.

    An annotation need not coincide with a whole-word router token, because
    real publisher focus spans may contain punctuation or multiple words.
    It must still be a valid, *exact* original Unicode-codepoint span.
    """
    if not isinstance(document, ContextDocument):
        raise TypeError("expected ContextDocument with original text offsets")
    if (type(mention) is not TextSpan or type(mention.start) is not int
            or type(mention.end) is not int or type(mention.surface) is not str
            or not 0 <= mention.start < mention.end <= len(document.text)
            or document.text[mention.start:mention.end] != mention.surface):
        raise ValueError("annotation must match an exact original text span")
    left = tuple(token.surface.casefold() for token in document.words
                 if token.end <= mention.start)
    right = tuple(token.surface.casefold() for token in document.words
                  if token.start >= mention.end)
    left_window = left[-5:]
    right_window = right[:5]
    window = left_window + right_window
    return PreparedMentionContext(
        document_sha256=document.sha256,
        word=mention.surface,
        start=mention.start, end=mention.end,
        byte_start=document.byte_offsets[mention.start],
        byte_end=document.byte_offsets[mention.end],
        focus_casefold=mention.surface.casefold(),
        full_tokens=left+right,
        window_tokens=window,
        left_tokens=left_window,
        right_tokens=right_window,
        local_bigrams=_bigrams(left_window)+_bigrams(right_window),
        local_char_trigrams=_chargrams(window),
        left_neighbor=left[-1] if left else None,
        right_neighbor=right[0] if right else None,
        relative_focus_position=mention.start/max(1, len(document.text)),
    )


def compare_prepared_contexts(left: PreparedMentionContext,
                              right: PreparedMentionContext) -> ContextPairFeatures:
    """Compare two complete prepared snapshots without reading source text.

    All nine measurements are bounded in [0,1] and unchanged when the two
    context sides are exchanged. No meaning is inferred here.
    """
    if type(left) is not PreparedMentionContext or type(right) is not PreparedMentionContext:
        raise TypeError("pair comparison requires explicit prepared snapshots")
    window_diff = abs(left.window_length-right.window_length)/max(
        1, left.window_length, right.window_length)
    return ContextPairFeatures(
        whole_jaccard=_jaccard(left.full_tokens, right.full_tokens),
        window_jaccard=_jaccard(left.window_tokens, right.window_tokens),
        nearest_left_same=float(
            left.left_neighbor is not None and left.left_neighbor == right.left_neighbor),
        nearest_right_same=float(
            left.right_neighbor is not None and left.right_neighbor == right.right_neighbor),
        local_bigram_jaccard=_jaccard(left.local_bigrams, right.local_bigrams),
        local_char_trigram_jaccard=_jaccard(left.local_char_trigrams,
                                          right.local_char_trigrams),
        focus_form_same=float(left.focus_casefold == right.focus_casefold),
        relative_window_length_difference=window_diff,
        relative_focus_position_difference=abs(
            left.relative_focus_position-right.relative_focus_position),
    )
