"""Opt-in compact original-source contextual features (EXP039).

A feature-only consumer can compare many context mentions without copying
the complete source word tuple or rebuilding its full-token set per mention.
The original nine public ContextPairFeatures stay exactly unchanged.
Explicit materialize() restores a legacy PreparedMentionContext on demand.
No source word traversal, hidden cache, model import or source mutation.
"""

from bisect import bisect_left, bisect_right
from collections import Counter
from dataclasses import dataclass

from .context_document_index import CompiledMentionSource
from .context_features import (
    ContextPairFeatures, PreparedMentionContext, _bigrams, _chargrams,
)
from .sense_fusion import TextSpan


def _small_jaccard(left: frozenset, right: frozenset) -> float:
    if not left and not right:
        return 0.0
    return len(left & right) / len(left | right)


@dataclass(frozen=True, slots=True)
class CompactContextSource:
    """One trusted EXP037 index and source-level immutable lexical counts.

    count_words and count_values use the same sorted order; exact original
    UTF-8 coordinates and document SHA remain held by the original index.
    Building this costs one walk over *already folded tuples*, never a
    second ContextDocument.words traversal.
    """

    index: CompiledMentionSource
    unique_terms: frozenset[str]
    count_words: tuple[str, ...]
    count_values: tuple[int, ...]

    @property
    def document_sha256(self) -> str:
        return self.index.source_sha256

    @property
    def word_count(self) -> int:
        return len(self.index.folded_words)

    def prepare(self, mention: TextSpan) -> "CompactMentionEvidence":
        """Return full exact local features and excluded whole-source terms.

        This performs O(log word count + number of overlapping words +
        at most ten context tokens) work. It does NOT materialize any
        full_tokens tuple of length O(document words).
        """
        document = self.index.document
        if (type(mention) is not TextSpan or type(mention.start) is not int
                or type(mention.end) is not int
                or type(mention.surface) is not str
                or not 0 <= mention.start < mention.end <= len(document.text)
                or document.text[mention.start:mention.end] != mention.surface):
            raise ValueError("annotation must match an exact original text span")
        first_after_left = bisect_right(self.index.word_ends, mention.start)
        first_after_focus = bisect_left(self.index.word_starts, mention.end)
        words = self.index.folded_words
        # The exact original source words overlapping the focus are excluded
        # from full_tokens. Keep only those which disappear ENTIRELY from the
        # remaining set; repeated words outside the focus must be retained.
        removed_counts = Counter(words[first_after_left:first_after_focus])
        vanished = set()
        for word, count in removed_counts.items():
            pos = bisect_left(self.count_words, word)
            if (pos >= len(self.count_words) or self.count_words[pos] != word
                    or self.count_values[pos] < count):
                raise ValueError("inconsistent compact source word counts")
            if self.count_values[pos] == count:
                vanished.add(word)

        left_tokens = words[max(0, first_after_left-5):first_after_left]
        right_tokens = words[first_after_focus:first_after_focus+5]
        window_tokens = left_tokens + right_tokens
        bigrams = _bigrams(left_tokens) + _bigrams(right_tokens)
        chargrams = _chargrams(window_tokens)
        return CompactMentionEvidence(
            source=self, mention=mention,
            removed_whole_terms=frozenset(vanished),
            left_tokens=left_tokens,
            right_tokens=right_tokens,
            window_tokens=window_tokens,
            local_bigrams=bigrams,
            local_char_trigrams=chargrams,
            window_token_set=frozenset(window_tokens),
            local_bigram_set=frozenset(bigrams),
            local_char_trigram_set=frozenset(chargrams),
        )


@dataclass(frozen=True, slots=True)
class CompactMentionEvidence:
    """Original-coordinate feature view; full_tokens is not eagerly copied."""

    source: CompactContextSource
    mention: TextSpan
    removed_whole_terms: frozenset[str]
    left_tokens: tuple[str, ...]
    right_tokens: tuple[str, ...]
    window_tokens: tuple[str, ...]
    local_bigrams: tuple[tuple[str, str], ...]
    local_char_trigrams: tuple[str, ...]
    window_token_set: frozenset[str]
    local_bigram_set: frozenset[tuple[str, str]]
    local_char_trigram_set: frozenset[str]

    @property
    def document_sha256(self) -> str:
        return self.source.document_sha256

    @property
    def word(self) -> str:
        return self.mention.surface

    @property
    def start(self) -> int:
        return self.mention.start

    @property
    def end(self) -> int:
        return self.mention.end

    @property
    def byte_start(self) -> int:
        return self.source.index.document.byte_offsets[self.start]

    @property
    def byte_end(self) -> int:
        return self.source.index.document.byte_offsets[self.end]

    @property
    def focus_casefold(self) -> str:
        return self.word.casefold()

    @property
    def left_neighbor(self) -> str | None:
        return self.left_tokens[-1] if self.left_tokens else None

    @property
    def right_neighbor(self) -> str | None:
        return self.right_tokens[0] if self.right_tokens else None

    @property
    def relative_focus_position(self) -> float:
        return self.start/max(1, len(self.source.index.document.text))

    @property
    def window_length(self) -> int:
        return len(self.window_tokens)

    @property
    def full_vocabulary_size(self) -> int:
        return len(self.source.unique_terms)-len(self.removed_whole_terms)

    def materialize(self) -> PreparedMentionContext:
        """Explicitly reconstruct original historical full_tokens on demand.

        This copies the entire historical source word tuple and is expensive
        for long documents; ordinary feature-only comparisons never call it.
        """
        return self.source.index.prepare(self.mention)


def compile_compact_context_source(
    index: CompiledMentionSource,
) -> CompactContextSource:
    """Build source-global immutable counts from already-derived tokens only."""
    if type(index) is not CompiledMentionSource:
        raise TypeError("expected trusted CompiledMentionSource")
    if (len(index.word_starts) != len(index.word_ends)
            or len(index.word_starts) != len(index.folded_words)
            or index.source_sha256 != index.document.sha256):
        raise ValueError("inconsistent compiled mention source")
    counts = Counter(index.folded_words)
    words = tuple(sorted(counts))
    return CompactContextSource(
        index=index, unique_terms=frozenset(words),
        count_words=words, count_values=tuple(counts[w] for w in words),
    )


def _whole_jaccard(
    left: CompactMentionEvidence, right: CompactMentionEvidence,
) -> float:
    """Exact Jaccard of global source term sets minus fully excluded terms."""
    a, b = left.source.unique_terms, right.source.unique_terms
    removed = left.removed_whole_terms | right.removed_whole_terms
    if left.source is right.source:
        # Same source: both effective sets are subsets of the same original
        # set. Avoid copying either source set or scanning whole source tokens.
        both = len(a) - len(removed)
        either = len(a) - len(
            left.removed_whole_terms & right.removed_whole_terms
        )
    else:
        common = a & b
        both = len(common) - len(common & removed)
        either = (
            len(a) - len(left.removed_whole_terms)
            + len(b) - len(right.removed_whole_terms) - both
        )
    if either == 0:
        return 0.0
    return both / either


def compare_compact_contexts(
    left: CompactMentionEvidence, right: CompactMentionEvidence,
) -> ContextPairFeatures:
    """Compute the unchanged nine features from explicit compact evidence."""
    if (type(left) is not CompactMentionEvidence
            or type(right) is not CompactMentionEvidence):
        raise TypeError("comparison requires two compact mention views")
    window_diff = abs(left.window_length-right.window_length)/max(
        1, left.window_length, right.window_length
    )
    return ContextPairFeatures(
        whole_jaccard=_whole_jaccard(left,right),
        window_jaccard=_small_jaccard(
            left.window_token_set,right.window_token_set
        ),
        nearest_left_same=float(
            left.left_neighbor is not None
            and left.left_neighbor==right.left_neighbor
        ),
        nearest_right_same=float(
            left.right_neighbor is not None
            and left.right_neighbor==right.right_neighbor
        ),
        local_bigram_jaccard=_small_jaccard(
            left.local_bigram_set,right.local_bigram_set
        ),
        local_char_trigram_jaccard=_small_jaccard(
            left.local_char_trigram_set,right.local_char_trigram_set
        ),
        focus_form_same=float(left.focus_casefold==right.focus_casefold),
        relative_window_length_difference=window_diff,
        relative_focus_position_difference=abs(
            left.relative_focus_position-right.relative_focus_position
        ),
    )
