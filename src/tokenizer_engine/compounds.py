"""Reversible, lexicon-driven compound segmentation with optional linking forms.

This is *not* a trained tokenizer or a claim that the component lemmas are
linguistically correct. The caller supplies word-form frequencies and any
licensing/provenance checks. Splits use the exact input Unicode codepoints.
"""

from bisect import bisect_right
from dataclasses import dataclass
from types import MappingProxyType
import math
from typing import Mapping


@dataclass(frozen=True)
class CompoundPiece:
    """One contiguous surface span, with its possible lexeme analysis."""
    surface: str
    lexeme: str | None
    start: int                 # Unicode codepoint position in the original word
    end: int
    byte_start: int            # UTF-8 byte position in the original word
    byte_end: int
    linker: str = ""          # literal surface linker attached to the left piece
    edit: str = ""            # e.g. 'drop_final_e_add_s'


@dataclass(frozen=True)
class CompoundAnalysis:
    word: str
    pieces: tuple[CompoundPiece, ...]
    score: float
    status: str                # 'recognized', 'unknown', or 'empty'

    @property
    def is_compound(self) -> bool:
        return self.status == "recognized" and len(self.pieces) > 1

    @property
    def boundaries(self) -> tuple[int, ...]:
        return tuple(p.end for p in self.pieces[:-1])

    @property
    def byte_boundaries(self) -> tuple[int, ...]:
        return tuple(p.byte_end for p in self.pieces[:-1])

    def verify_round_trip(self) -> bool:
        """Check every original codepoint and byte is covered exactly once."""
        offset = byte_offset = 0
        for piece in self.pieces:
            if (piece.start != offset or piece.byte_start != byte_offset
                    or piece.surface != self.word[piece.start:piece.end]):
                return False
            offset, byte_offset = piece.end, piece.byte_end
            if len(self.word[:offset].encode("utf-8")) != byte_offset:
                return False
        return offset == len(self.word) and byte_offset == len(self.word.encode("utf-8"))


@dataclass(frozen=True)
class CompoundDecision:
    """Safe output plus ranked hypotheses when a word has lexical ambiguity.

    Abstention is a conservative structural policy: it is not confidence,
    probability calibration, or proof of the word's intended semantics.
    """
    word: str
    safe: CompoundAnalysis
    suggested: CompoundAnalysis
    alternatives: tuple[CompoundAnalysis, ...]
    whole_word: CompoundAnalysis | None
    competing_compound: CompoundAnalysis | None
    abstained: bool
    reason: str


@dataclass(frozen=True)
class _Entry:
    lexeme: str
    surface: str
    frequency: float
    linker: str = ""
    edit: str = ""


class _Node:
    __slots__ = ("children", "entries")

    def __init__(self) -> None:
        self.children: dict[str, _Node] = {}
        self.entries: list[_Entry] = []


class CompoundTokenizer:
    """Rank exact reversible compound analyses with an additive lattice DP.

    Frequencies are positive *relative weights*, not estimated probabilities.
    Morphological candidates are optional and NEVER licensed dictionary truth.
    Use analyze(word) to retain an unsplit unknown when evidence is weak.

    A linker is included inside the left surface span: 'skogs' + 'väg',
    lexemes ('skog', 'väg'), linker 's'. This intentionally never drops bytes.
    """

    def __init__(self, frequencies: Mapping[str, float], *,
                 allow_s: bool = True, allow_e: bool = False,
                 allow_drop_e_s: bool = True, min_lexeme_length: int = 2,
                 max_parts: int = 4, max_word_length: int = 128,
                 split_penalty: float = 2.0, linker_penalty: float = 0.8,
                 edit_penalty: float = 0.5, whole_bonus: float = 1.5,
                 unknown_score: float = 0.0) -> None:
        if not isinstance(frequencies, Mapping):
            raise TypeError("frequencies must be a mapping")
        if (type(min_lexeme_length) is not int or min_lexeme_length < 2 or
                type(max_parts) is not int or not 2 <= max_parts <= 8 or
                type(max_word_length) is not int or not 2 <= max_word_length <= 4096):
            raise ValueError("invalid size limits")
        if any(type(x) is not bool for x in (allow_s, allow_e, allow_drop_e_s)):
            raise TypeError("linking flags must be booleans")
        for name, value in (("split_penalty", split_penalty),
                            ("linker_penalty", linker_penalty),
                            ("edit_penalty", edit_penalty),
                            ("whole_bonus", whole_bonus),
                            ("unknown_score", unknown_score)):
            if (type(value) not in (int, float) or not math.isfinite(value)
                    or (name != "unknown_score" and value < 0)):
                raise ValueError(f"invalid {name}")
        self.max_parts = max_parts
        self.max_word_length = max_word_length
        self.split_penalty = float(split_penalty)
        self.linker_penalty = float(linker_penalty)
        self.edit_penalty = float(edit_penalty)
        self.whole_bonus = float(whole_bonus)
        self.unknown_score = float(unknown_score)
        self._root = _Node()
        for word, frequency in frequencies.items():
            if (not isinstance(word, str) or not word or
                    len(word) < min_lexeme_length or len(word) > max_word_length or
                    any(c.isspace() for c in word)):
                raise ValueError("invalid lexicon word")
            try:
                word.encode("utf-8")
            except UnicodeEncodeError as exc:
                raise ValueError("lexicon words must be valid UTF-8") from exc
            if (type(frequency) not in (int, float) or not math.isfinite(frequency)
                    or frequency <= 0):
                raise ValueError("frequency weights must be positive finite numbers")
        self._whole_weights = {word: float(freq) for word, freq in frequencies.items()}
        for word, frequency in sorted(frequencies.items()):
            freq = float(frequency)
            self._insert(_Entry(word, word, freq))
            if allow_s and len(word) >= 3:
                self._insert(_Entry(word, word + "s", freq, "s"))
            if allow_e and len(word) >= 3:
                self._insert(_Entry(word, word + "e", freq, "e"))
            if allow_drop_e_s and len(word) >= 4 and word.endswith("e"):
                self._insert(_Entry(word, word[:-1] + "s", freq, "s", "drop_final_e_add_s"))

    @property
    def lexeme_log_weights(self) -> Mapping[str, float]:
        """Opt-in cached, read-only log1p(frequency) per original lexeme.

        The lookup table is first built only when a consumer explicitly asks
        for derived scoring evidence. It does NOT change the default analyzer,
        its DP costs, numeric operations, ranking, or cold initialization.
        Returning a fresh O(1) mapping proxy keeps this object pickleable.
        Callers may retain the view across downstream scoring operations.
        """
        terms = getattr(self, "_compiled_log_weights", None)
        if terms is None:
            terms = {
                word: math.log1p(frequency)
                for word, frequency in self._whole_weights.items()
            }
            self._compiled_log_weights = terms
        return MappingProxyType(terms)

    def _insert(self, entry: _Entry) -> None:
        node = self._root
        for char in entry.surface:
            node = node.children.setdefault(char, _Node())
        if entry not in node.entries:
            node.entries.append(entry)

    def _edges(self, word: str, offset: int) -> list[tuple[int, _Entry]]:
        node = self._root
        edges = []
        for i in range(offset, len(word)):
            node = node.children.get(word[i])
            if node is None:
                break
            for entry in node.entries:
                if i + 1 == len(word) and entry.linker:
                    continue  # no dangling linking element at the end
                edges.append((i + 1, entry))
        return edges

    @staticmethod
    def _key(item: tuple[float, tuple[tuple[int, int, _Entry], ...]]):
        score, path = item
        return (-score, len(path), tuple((a, b, e.lexeme, e.linker, e.edit)
                                         for a, b, e in path))

    def analyze(self, word: str, *, top_k: int = 1) -> tuple[CompoundAnalysis, ...]:
        """Return 1..top_k distinct best analyses including safe unknown fallback.

        The top-k DP is exact for this additive score and per-state capacity:
        all prefixes ending at the same (position, component count) admit the
        same suffixes, so pruning below k cannot affect the global top k.
        """
        if not isinstance(word, str):
            raise TypeError("word must be a string")
        if type(top_k) is not int or not 1 <= top_k <= 16:
            raise ValueError("top_k must be in 1..16")
        if len(word) > self.max_word_length:
            raise ValueError("word exceeds configured length limit")
        try:
            original_bytes = word.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise ValueError("word must contain valid Unicode scalars") from exc
        if not word:
            return (CompoundAnalysis("", (), 0.0, "empty"),)
        n = len(word)
        prefix_bytes = [0]
        for char in word:
            prefix_bytes.append(prefix_bytes[-1] + len(char.encode("utf-8")))
        assert prefix_bytes[-1] == len(original_bytes)
        # Each state retains up to k ordered paths and their original full
        # comparison keys. Reusing these keys avoids sorting the entire bounded
        # bucket after *every* new lexical edge, without changing tie order.
        first = (0.0, ())
        states = {(0, 0): ([first], [self._key(first)])}
        outgoing = [self._edges(word, i) for i in range(n)]
        for pos in range(n):
            for count in range(self.max_parts):
                group = states.get((pos, count))
                if not group:
                    continue
                partials = group[0]
                if not partials:
                    continue
                for end, entry in outgoing[pos]:
                    for score, path in partials:
                        new_score = score + math.log1p(entry.frequency)
                        if count:
                            new_score -= self.split_penalty
                        elif end == n:
                            new_score += self.whole_bonus
                        if entry.linker:
                            new_score -= self.linker_penalty
                        if entry.edit:
                            new_score -= self.edit_penalty
                        candidate = (new_score, path + ((pos, end, entry),))
                        key = (end, count + 1)
                        bucket, ranks = states.setdefault(key, ([], []))
                        rank = self._key(candidate)
                        # Match Python's stable sort: candidates with equal
                        # ordering keys go *after* existing paths.
                        index = bisect_right(ranks, rank)
                        if index >= top_k:
                            continue
                        bucket.insert(index, candidate)
                        ranks.insert(index, rank)
                        if len(bucket) > top_k:
                            bucket.pop()
                            ranks.pop()
        complete = []
        for count in range(1, self.max_parts + 1):
            group = states.get((n, count))
            if group:
                complete.extend(group[0])
        complete.sort(key=self._key)
        final: list[CompoundAnalysis] = []
        seen: set[tuple] = set()
        for score, path in complete:
            # Keep the fallback as an alternative even when a lexical analysis exists.
            if score < self.unknown_score:
                continue
            pieces = tuple(CompoundPiece(entry.surface, entry.lexeme, a, b,
                                         prefix_bytes[a], prefix_bytes[b], entry.linker,
                                         entry.edit) for a, b, entry in path)
            fingerprint = tuple((p.start, p.end, p.lexeme, p.linker, p.edit) for p in pieces)
            if fingerprint in seen:
                continue
            seen.add(fingerprint)
            final.append(CompoundAnalysis(word, pieces, score, "recognized"))
            if len(final) >= top_k:
                break
        if len(final) < top_k:
            unknown = CompoundAnalysis(word, (CompoundPiece(word, None, 0, n, 0,
                                                            len(original_bytes)),),
                                       self.unknown_score, "unknown")
            final.append(unknown)
        final.sort(key=lambda analysis: (-analysis.score, len(analysis.pieces),
                                         tuple((p.start, p.lexeme or "") for p in analysis.pieces)))
        return tuple(final[:top_k])

    def decide(self, word: str, *, top_k: int = 3) -> CompoundDecision:
        """Return a conservative output and explicit hypotheses on lexical clashes.

        If a recognized whole form can also be segmented as a recognized
        compound, there is no information in the surface alone about whether
        the speaker intended the simplex or the compound interpretation.
        Accordingly, `safe` retains the unsplit form and `abstained` is True.
        `suggested` and `alternatives` retain the unchanged score ranking.
        Use `analyze` when downstream context can adjudicate the ambiguity.

        Neither the decision nor the scores are calibrated probabilities.
        """
        if type(top_k) is not int or not 1 <= top_k <= 16:
            raise ValueError("top_k must be in 1..16")
        ranked = self.analyze(word, top_k=16)
        suggested = ranked[0]
        frequency = self._whole_weights.get(word)
        whole: CompoundAnalysis | None = None
        if frequency is not None:
            whole = CompoundAnalysis(
                word, (CompoundPiece(word, word, 0, len(word), 0,
                                     len(word.encode("utf-8"))),),
                math.log1p(frequency) + self.whole_bonus, "recognized")
        compound = next((candidate for candidate in ranked
                         if candidate.is_compound), None)
        clash = whole is not None and compound is not None
        return CompoundDecision(
            word=word,
            safe=whole if clash else suggested,
            suggested=suggested,
            alternatives=tuple(ranked[:top_k]),
            whole_word=whole,
            competing_compound=compound if clash else None,
            abstained=clash,
            reason="whole_word_vs_compound" if clash else "none")
