"""Opt-in compact, source-bound exact context features (EXP042).

A single compiled word source retains document-wide token frequencies. Each
mention keeps only the missing whole-context vocabulary types plus short
local evidence, without copying the long original full_tokens tuple.

There is NO global cache, trained model, word-sense inference, normalization,
implicit metadata trust, or change to the original PreparedMentionContext API.
"""
from bisect import bisect_left, bisect_right
from collections import Counter
from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

from .context_document_index import (
    CompiledMentionSource, compile_mention_source,
)
from .context_features import (
    ContextPairFeatures, PreparedMentionContext, _bigrams, _chargrams,
)
from .context_sets import _jaccard_sets
from .sense_fusion import TextSpan
from .sense_router import ContextDocument


@dataclass(frozen=True, slots=True)
class CompiledCompactContextSource:
    """One trusted-by-caller, source-scoped immutable vocabulary snapshot.

    `index`, `token_counts` and `vocabulary` are accessible to callers.
    `index.folded_words` stores the complete source ONCE; no mention-specific
    full_tokens tuple is materialized by `prepare()`.
    """

    index: CompiledMentionSource
    source_sha256: str
    token_counts: Mapping[str, int]
    vocabulary: frozenset[str]

    @property
    def document(self) -> ContextDocument:
        return self.index.document

    @property
    def word_count(self) -> int:
        return self.index.word_count

    def prepare(self, mention: TextSpan) -> "CompactMentionEvidence":
        """Derive exact context evidence without revisiting source word spans.

        Every source word overlapping the annotated focus is excluded. A
        surface disappears from the whole-context set *only* when all of its
        source occurrences lie inside the excluded coordinate interval.
        """
        idx = self.index
        document = idx.document
        if (type(mention) is not TextSpan or type(mention.start) is not int
                or type(mention.end) is not int
                or type(mention.surface) is not str
                or not 0 <= mention.start < mention.end <= len(document.text)
                or document.text[mention.start:mention.end] != mention.surface):
            raise ValueError("annotation must match an exact original text span")
        left_end = bisect_right(idx.word_ends, mention.start)
        right_begin = bisect_left(idx.word_starts, mention.end)
        left_window = idx.folded_words[max(0, left_end - 5):left_end]
        right_window = idx.folded_words[right_begin:right_begin + 5]
        window = left_window + right_window

        # A usually tiny excluded interval; no copy of either full side.
        excluded_counts = Counter(idx.folded_words[left_end:right_begin])
        missing = frozenset(
            word for word, removed in excluded_counts.items()
            if removed == self.token_counts[word]
        )
        bigrams = _bigrams(left_window) + _bigrams(right_window)
        trigrams = _chargrams(window)
        return CompactMentionEvidence(
            source=self,
            word=mention.surface,
            start=mention.start,
            end=mention.end,
            byte_start=document.byte_offsets[mention.start],
            byte_end=document.byte_offsets[mention.end],
            focus_casefold=mention.surface.casefold(),
            missing_full_types=missing,
            left_tokens=left_window,
            right_tokens=right_window,
            window_tokens=window,
            local_bigrams=bigrams,
            local_char_trigrams=trigrams,
            left_neighbor=left_window[-1] if left_window else None,
            right_neighbor=right_window[0] if right_window else None,
            relative_focus_position=mention.start / max(1, len(document.text)),
            window_token_set=frozenset(window),
            local_bigram_set=frozenset(bigrams),
            local_char_trigram_set=frozenset(trigrams),
        )


@dataclass(frozen=True, slots=True)
class CompactMentionEvidence:
    """Immutable original offsets and local evidence, without full_tokens.

    Accessing `full_token_set` or `materialize_prepared()` explicitly
    reconstructs large source information; ordinary comparisons do neither.
    """

    source: CompiledCompactContextSource
    word: str
    start: int
    end: int
    byte_start: int
    byte_end: int
    focus_casefold: str
    missing_full_types: frozenset[str]
    left_tokens: tuple[str, ...]
    right_tokens: tuple[str, ...]
    window_tokens: tuple[str, ...]
    local_bigrams: tuple[tuple[str, str], ...]
    local_char_trigrams: tuple[str, ...]
    left_neighbor: str | None
    right_neighbor: str | None
    relative_focus_position: float
    window_token_set: frozenset[str]
    local_bigram_set: frozenset[tuple[str, str]]
    local_char_trigram_set: frozenset[str]

    @property
    def document_sha256(self) -> str:
        return self.source.source_sha256

    @property
    def window_length(self) -> int:
        return len(self.window_tokens)

    @property
    def full_token_set(self) -> frozenset[str]:
        """Optional, potentially expensive, materialized full vocabulary."""
        return self.source.vocabulary - self.missing_full_types

    def materialize_prepared(self) -> PreparedMentionContext:
        """Explicit compatibility adapter; copies original full_tokens."""
        return self.source.index.prepare(TextSpan(self.start, self.end, self.word))


def compile_compact_context_from_index(
    index: CompiledMentionSource,
) -> CompiledCompactContextSource:
    """Reuse an existing EXP037 index; NEVER revisit document.words."""
    if type(index) is not CompiledMentionSource:
        raise TypeError("expected an EXP037 CompiledMentionSource")
    counts = Counter(index.folded_words)
    return CompiledCompactContextSource(
        index=index,
        source_sha256=index.source_sha256,
        token_counts=MappingProxyType(dict(counts)),
        vocabulary=frozenset(counts),
    )


def compile_compact_context_source(
    document: ContextDocument,
) -> CompiledCompactContextSource:
    """Scan original document.words once, then reuse compact source counts."""
    return compile_compact_context_from_index(compile_mention_source(document))


def _whole_jaccard(left: CompactMentionEvidence,
                   right: CompactMentionEvidence) -> float:
    """Exact set Jaccard without expanding a per-mention full-token tuple."""
    av, bv = left.source.vocabulary, right.source.vocabulary
    am, bm = left.missing_full_types, right.missing_full_types
    if left.source is right.source:
        # Same immutable document vocabulary; only lost lexeme types differ.
        intersection = len(av) - len(am | bm)
    else:
        # (A - Ma) ∩ (B - Mb): inclusion/exclusion, including shared losses.
        intersection = (len(av & bv) - len(am & bv)
                        - len(bm & av) + len(am & bm))
    union = (len(av) - len(am)) + (len(bv) - len(bm)) - intersection
    return intersection / union if union else 0.0


def _features_with_whole_jaccard(
    left: CompactMentionEvidence,
    right: CompactMentionEvidence,
    whole_jaccard: float,
) -> ContextPairFeatures:
    """One exact nine-feature assembly shared by regular and paired routes.

    EXP045 passes an externally compiled *exact* whole-context Jaccard;
    the public comparator still computes its original value itself.
    Keeping all other feature mathematics here prevents divergence.
    """
    window_diff = abs(left.window_length - right.window_length) / max(
        1, left.window_length, right.window_length
    )
    return ContextPairFeatures(
        whole_jaccard=whole_jaccard,
        window_jaccard=_jaccard_sets(left.window_token_set, right.window_token_set),
        nearest_left_same=float(
            left.left_neighbor is not None
            and left.left_neighbor == right.left_neighbor
        ),
        nearest_right_same=float(
            left.right_neighbor is not None
            and left.right_neighbor == right.right_neighbor
        ),
        local_bigram_jaccard=_jaccard_sets(
            left.local_bigram_set, right.local_bigram_set
        ),
        local_char_trigram_jaccard=_jaccard_sets(
            left.local_char_trigram_set, right.local_char_trigram_set
        ),
        focus_form_same=float(left.focus_casefold == right.focus_casefold),
        relative_window_length_difference=window_diff,
        relative_focus_position_difference=abs(
            left.relative_focus_position - right.relative_focus_position
        ),
    )


def compare_compact_contexts(
    left: CompactMentionEvidence,
    right: CompactMentionEvidence,
) -> ContextPairFeatures:
    """Return all nine original features, exact and source-independent.

    Pair inputs may belong to one compiled source, to separately compiled
    copies of the same text, or to distinct documents. Source digests are
    retained but not treated as an identity/authentication substitute.
    """
    if type(left) is not CompactMentionEvidence or type(right) is not CompactMentionEvidence:
        raise TypeError("pair comparison requires two compact mention snapshots")
    return _features_with_whole_jaccard(left, right, _whole_jaccard(left, right))
