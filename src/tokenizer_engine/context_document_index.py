"""Opt-in one-scan original document-word index for many focus mentions.

No lexical data, model, global cache, score, or default behavior changes.
Public coordinates are Unicode codepoint offsets, not UTF-8 byte offsets.
The original ContextDocument retains its source SHA256 and exact byte table.
"""
from bisect import bisect_left, bisect_right
from dataclasses import dataclass

from .context_features import (
    PreparedMentionContext, _bigrams, _chargrams,
)
from .sense_fusion import TextSpan
from .sense_router import ContextDocument


@dataclass(frozen=True, slots=True)
class CompiledMentionSource:
    """Expose the exact original document and once-derived word evidence.

    `word_starts`, `word_ends`, and `folded_words` are immutable tuples.
    Only a trusted, unchanged `ContextDocument` may be reused with its
    original annotations. This is not a publisher provenance authenticator;
    a manually forged ContextDocument cannot be independently verified.
    """

    document: ContextDocument
    source_sha256: str
    word_starts: tuple[int, ...]
    word_ends: tuple[int, ...]
    folded_words: tuple[str, ...]

    @property
    def word_count(self) -> int:
        return len(self.folded_words)

    def prepare(self, mention: TextSpan) -> PreparedMentionContext:
        """Prepare exact source-bound features without reading `document.words`.

        Binary searches skip every word span overlapping the annotated
        focus, including punctuation-containing and multiword annotations.
        This still constructs the historical full_tokens tuple for exact
        API parity, so full-token copying remains O(document word count).
        """
        document = self.document
        if (type(mention) is not TextSpan or type(mention.start) is not int
                or type(mention.end) is not int
                or type(mention.surface) is not str
                or not 0 <= mention.start < mention.end <= len(document.text)
                or document.text[mention.start:mention.end] != mention.surface):
            raise ValueError("annotation must match an exact original text span")

        left_end = bisect_right(self.word_ends, mention.start)
        right_start = bisect_left(self.word_starts, mention.end)
        left = self.folded_words[:left_end]
        right = self.folded_words[right_start:]
        left_window, right_window = left[-5:], right[:5]
        window = left_window + right_window

        return PreparedMentionContext(
            document_sha256=self.source_sha256,
            word=mention.surface,
            start=mention.start, end=mention.end,
            byte_start=document.byte_offsets[mention.start],
            byte_end=document.byte_offsets[mention.end],
            focus_casefold=mention.surface.casefold(),
            full_tokens=left + right,
            window_tokens=window,
            left_tokens=left_window,
            right_tokens=right_window,
            local_bigrams=_bigrams(left_window) + _bigrams(right_window),
            local_char_trigrams=_chargrams(window),
            left_neighbor=left[-1] if left else None,
            right_neighbor=right[0] if right else None,
            relative_focus_position=mention.start/max(1, len(document.text)),
        )


def compile_mention_source(document: ContextDocument) -> CompiledMentionSource:
    """Traverse the original document's word spans exactly once.

    Source-ordered, nonoverlapping exact spans are required for binary
    searches. This validation is performed during the same sole traversal,
    not in a second pass. No word spans are visited during `prepare()`.
    """
    if not isinstance(document, ContextDocument):
        raise TypeError("expected ContextDocument with original text offsets")
    starts: list[int] = []
    ends: list[int] = []
    words: list[str] = []
    previous_end = 0

    for span in document.words:
        if (type(span) is not TextSpan
                or type(span.start) is not int or type(span.end) is not int
                or type(span.surface) is not str
                or not previous_end <= span.start < span.end <= len(document.text)
                or document.text[span.start:span.end] != span.surface):
            raise ValueError("source word spans must be exact and ordered")
        starts.append(span.start)
        ends.append(span.end)
        words.append(span.surface.casefold())
        previous_end = span.end

    if len(document.byte_offsets) != len(document.text) + 1:
        raise ValueError("document byte offsets do not cover original source")

    return CompiledMentionSource(
        document=document,
        source_sha256=document.sha256,
        word_starts=tuple(starts),
        word_ends=tuple(ends),
        folded_words=tuple(words),
    )
