"""Caller-owned opt-in batch reuse of already derived streaming lexical evidence.

Consume the source iterable exactly once. Each *distinct exact surface* is
analyzed once, including all conservative whole-word safeguards, with an
immutable, pickle-compatible output (no MappingProxyType or global cache).
The default tokenizer and one-shot preparation APIs are unchanged.
"""

from bisect import bisect_left
from dataclasses import dataclass
from typing import Iterable

from .streaming_compounds import StreamingCompoundTokenizer
from .streaming_prepared import PreparedStreamingCompound, prepare_streaming_compound


@dataclass(frozen=True)
class PreparedStreamingBatch:
    """Immutable original-order occurrences referencing sealed unique results.

    `words` and `occurrence_indices` retain the exact original input order.
    `unique_words` is sorted for O(log n) direct exact-word lookup. No new
    lexical analysis, codec callback or source file traversal occurs on reads.
    Counts describe source work; physical callback savings must be measured
    by an instrumented tokenizer rather than inferred from these counts.
    """

    words: tuple[str, ...]
    unique_words: tuple[str, ...]
    unique_prepared: tuple[PreparedStreamingCompound, ...]
    occurrence_indices: tuple[int, ...]

    def __post_init__(self):
        if (type(self.words) is not tuple
                or type(self.unique_words) is not tuple
                or type(self.unique_prepared) is not tuple
                or type(self.occurrence_indices) is not tuple
                or len(self.words) != len(self.occurrence_indices)
                or len(self.unique_words) != len(self.unique_prepared)
                or any(type(word) is not str for word in self.words)
                or tuple(sorted(set(self.unique_words))) != self.unique_words
                or any(type(prepared) is not PreparedStreamingCompound
                       or prepared.word != word
                       for word, prepared in zip(self.unique_words,
                                                 self.unique_prepared))
                or any(type(index) is not int
                       or index < 0 or index >= len(self.unique_prepared)
                       or self.unique_words[index] != word
                       for word, index in zip(self.words, self.occurrence_indices))
                or set(self.words) != set(self.unique_words)):
            raise ValueError("inconsistent prepared streaming batch")

    @property
    def occurrence_count(self) -> int:
        return len(self.words)

    @property
    def unique_count(self) -> int:
        return len(self.unique_words)

    @property
    def reused_occurrence_count(self) -> int:
        return self.occurrence_count - self.unique_count

    @property
    def scanned_positions(self) -> int:
        """Source positions of unique analyses, not an instrumented callback count."""
        return sum(prepared.scanned_positions for prepared in self.unique_prepared)

    def at(self, position: int) -> PreparedStreamingCompound:
        """Replay the prepared original occurrence without lexical rescanning."""
        if type(position) is not int or not 0 <= position < len(self.words):
            raise IndexError("occurrence index out of range")
        return self.unique_prepared[self.occurrence_indices[position]]

    def for_word(self, word: str) -> PreparedStreamingCompound:
        """Look up an exact original surface in O(log unique_count)."""
        if type(word) is not str:
            raise TypeError("word must be a plain string")
        index = bisect_left(self.unique_words, word)
        if index == len(self.unique_words) or self.unique_words[index] != word:
            raise KeyError(word)
        return self.unique_prepared[index]


def prepare_streaming_batch(
    tokenizer: StreamingCompoundTokenizer,
    words: Iterable[str],
    *,
    max_occurrences: int = 100_000,
) -> PreparedStreamingBatch:
    """Compile each distinct exact surface once, consuming `words` once.

    Unlike a hidden cross-request cache, the caller explicitly owns the
    result and its lifetime. This path may add overhead for all-unique/cold
    input; prefer `prepare_streaming_compound` for one-shot processing.
    """
    if not isinstance(tokenizer, StreamingCompoundTokenizer):
        raise TypeError("expected StreamingCompoundTokenizer")
    if isinstance(words, (str, bytes)) or not isinstance(words, Iterable):
        raise TypeError("words must be an iterable of exact surface strings")
    if type(max_occurrences) is not int or not 1 <= max_occurrences <= 1_000_000:
        raise ValueError("max_occurrences must be in 1..1000000")

    originals: list[str] = []
    prepared_by_word: dict[str, PreparedStreamingCompound] = {}
    for word in words:
        if len(originals) >= max_occurrences:
            raise ValueError("batch exceeds max_occurrences")
        if type(word) is not str:
            raise TypeError("batch word must be a plain string")
        if word not in prepared_by_word:
            prepared_by_word[word] = prepare_streaming_compound(tokenizer, word)
        originals.append(word)

    sorted_words = tuple(sorted(prepared_by_word))
    position_by_word = {word: i for i, word in enumerate(sorted_words)}
    return PreparedStreamingBatch(
        words=tuple(originals),
        unique_words=sorted_words,
        unique_prepared=tuple(prepared_by_word[word] for word in sorted_words),
        occurrence_indices=tuple(position_by_word[word] for word in originals),
    )
