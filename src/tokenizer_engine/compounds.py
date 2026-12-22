"""Reversible, lexicon-driven compound segmentation with optional linking forms.

This is *not* a trained tokenizer or a claim that the component lemmas are
linguistically correct. The caller supplies word-form frequencies and any
licensing/provenance checks. Splits use the exact input Unicode codepoints.
"""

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
    status: str                # 'recognized', 'partial', 'unknown', 'empty'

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
    # Position constraint enforced in _edges, where the full word is known:
    # "" (anywhere), "nonfinal" (stem allomorph, must be followed by another
    # piece), "final" (inflected head, must end the word), or "degeminated"
    # (surface lost its initial consonant to a preceding identical double).
    # Every DP variant and edge compiler in this package obtains candidate
    # edges through _edges(word, pos), so filtering there keeps all of them
    # consistent without widening their edge representations.
    constraint: str = ""


# Swedish noun-head inflection suffixes admitted by allow_head_inflection.
# This is a bounded, explicit inventory, not a morphological analyzer: it
# does not know gender, declension class, or stem-vowel changes (bok/böcker,
# man/män), so it will overgenerate for a given lexeme. The shared
# edit_penalty is the only score control; gold evaluation must decide
# whether the recall gain outweighs the false analyses.
_HEAD_INFLECTION_SUFFIXES = (
    "en", "et", "n", "t",          # definite singular
    "ar", "er", "or",              # indefinite plural
    "arna", "erna", "orna", "na",  # definite plural
)
# Final -a/-e stems drop that vowel before some plural suffixes:
# flicka/flickor/flickorna, pojke/pojkar/pojkarna.
_HEAD_INFLECTION_DROP_A = ("or", "orna")
_HEAD_INFLECTION_DROP_E = ("ar", "arna")
_CONSONANTS = frozenset("bcdfghjklmnpqrstvwxzBCDFGHJKLMNPQRSTVWXZ")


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

    Swedish stem-allomorph families are opt-in and default off, so existing
    analyses and receipts are unchanged. Each flag admits one transition
    family, making ablation arms configurations rather than code forks:
    allow_a (linking -a-, barnaskara), allow_drop_final_vowel (skola ->
    skol- in skolbok, pojke -> pojk- in pojkvän), allow_replace_final_a
    (kyrka -> kyrko- in kyrkogård, gata -> gatu- in gatukök),
    allow_degemination (ägg + gula -> äggula, buss + station -> busstation)
    and allow_head_inflection (final piece carries noun inflection, as in
    arbetsplatserna). Stem allomorphs are nonfinal-only, inflected heads
    final-only, and degemination requires the identical double consonant
    immediately before the piece in the surface. All edit families share
    edit_penalty (the policy-reranking lattice represents one edit penalty);
    no family is tuned or promoted without real gold evaluation.
    """

    def __init__(self, frequencies: Mapping[str, float], *,
                 allow_s: bool = True, allow_e: bool = False,
                 allow_drop_e_s: bool = True,
                 allow_a: bool = False,
                 allow_drop_final_vowel: bool = False,
                 allow_replace_final_a: bool = False,
                 allow_degemination: bool = False,
                 allow_head_inflection: bool = False,
                 allow_unknown_span: bool = False,
                 unknown_span_penalty: float = 0.0,
                 unknown_span_per_char: float = 0.05,
                 unknown_min_length: int = 3,
                 structural_abstention: bool = False,
                 min_lexeme_length: int = 2,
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
        if any(type(x) is not bool for x in (
                allow_s, allow_e, allow_drop_e_s, allow_a,
                allow_drop_final_vowel, allow_replace_final_a,
                allow_degemination, allow_head_inflection,
                allow_unknown_span, structural_abstention)):
            raise TypeError("linking flags must be booleans")
        if type(unknown_min_length) is not int or unknown_min_length < 2:
            raise ValueError("invalid unknown_min_length")
        for name, value in (("split_penalty", split_penalty),
                            ("linker_penalty", linker_penalty),
                            ("edit_penalty", edit_penalty),
                            ("whole_bonus", whole_bonus),
                            ("unknown_span_penalty", unknown_span_penalty),
                            ("unknown_span_per_char", unknown_span_per_char),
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
        # Unknown-span partial analysis is analyze()/decide()-only: the
        # lexical-source and policy-rerank edge compilers represent known
        # lexemes only and do not inherit it. Default off.
        self.allow_unknown_span = allow_unknown_span
        self.unknown_span_penalty = float(unknown_span_penalty)
        self.unknown_span_per_char = float(unknown_span_per_char)
        self.unknown_min_length = unknown_min_length
        self.structural_abstention = structural_abstention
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
        # Output-affecting configuration, retained so contract provenance
        # can fingerprint it; the flags are otherwise baked into the trie.
        self._config = {
            "allow_s": allow_s, "allow_e": allow_e,
            "allow_drop_e_s": allow_drop_e_s, "allow_a": allow_a,
            "allow_drop_final_vowel": allow_drop_final_vowel,
            "allow_replace_final_a": allow_replace_final_a,
            "allow_degemination": allow_degemination,
            "allow_head_inflection": allow_head_inflection,
            "allow_unknown_span": allow_unknown_span,
            "unknown_span_penalty": float(unknown_span_penalty),
            "unknown_span_per_char": float(unknown_span_per_char),
            "unknown_min_length": unknown_min_length,
            "structural_abstention": structural_abstention,
            "min_lexeme_length": min_lexeme_length,
            "max_parts": max_parts, "max_word_length": max_word_length,
            "split_penalty": float(split_penalty),
            "linker_penalty": float(linker_penalty),
            "edit_penalty": float(edit_penalty),
            "whole_bonus": float(whole_bonus),
            "unknown_score": float(unknown_score),
        }
        self._contract_fingerprint: str | None = None
        for word, frequency in sorted(frequencies.items()):
            freq = float(frequency)
            self._insert(_Entry(word, word, freq))
            if allow_s and len(word) >= 3:
                self._insert(_Entry(word, word + "s", freq, "s"))
            if allow_e and len(word) >= 3:
                self._insert(_Entry(word, word + "e", freq, "e"))
            if allow_drop_e_s and len(word) >= 4 and word.endswith("e"):
                self._insert(_Entry(word, word[:-1] + "s", freq, "s", "drop_final_e_add_s"))
            if allow_a and len(word) >= 3:
                self._insert(_Entry(word, word + "a", freq, "a"))
            if allow_drop_final_vowel and len(word) >= 4 and word[-1] in "ae":
                self._insert(_Entry(word, word[:-1], freq, "",
                                    f"drop_final_{word[-1]}", "nonfinal"))
            if allow_replace_final_a and len(word) >= 4 and word.endswith("a"):
                for replacement in "ou":
                    self._insert(_Entry(
                        word, word[:-1] + replacement, freq, "",
                        f"replace_final_a_with_{replacement}", "nonfinal"))
            if (allow_degemination and len(word) >= 3
                    and word[0] in _CONSONANTS and word[1] != word[0]):
                self._insert(_Entry(word, word[1:], freq, "",
                                    "drop_initial_duplicate_consonant",
                                    "degeminated"))
            if allow_head_inflection and len(word) >= 3:
                for suffix in _HEAD_INFLECTION_SUFFIXES:
                    self._insert(_Entry(word, word + suffix, freq, "",
                                        f"head_inflection_{suffix}", "final"))
                drop_suffixes = ()
                if word.endswith("a"):
                    drop_suffixes = _HEAD_INFLECTION_DROP_A
                elif word.endswith("e"):
                    drop_suffixes = _HEAD_INFLECTION_DROP_E
                for suffix in drop_suffixes:
                    self._insert(_Entry(
                        word, word[:-1] + suffix, freq, "",
                        f"drop_final_{word[-1]}_head_inflection_{suffix}",
                        "final"))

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
                if entry.constraint == "nonfinal" and i + 1 == len(word):
                    continue  # stem allomorph must be followed by a piece
                if entry.constraint == "final" and i + 1 < len(word):
                    continue  # inflected head must end the word
                if entry.constraint == "degeminated":
                    # The surface must show exactly the identical double
                    # consonant immediately before this piece: ägg|ula.
                    # A single or triple consonant is a different form.
                    letter = entry.lexeme[0]
                    if (offset < 2 or word[offset - 2:offset] != letter * 2
                            or (offset >= 3 and word[offset - 3] == letter)):
                        continue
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
        all prefixes ending at the same (position, piece count, used unknown) admit the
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
        outgoing = [self._edges(word, i) for i in range(n)]
        return self._rank_paths(word, top_k, prefix_bytes, outgoing)

    def _rank_paths(self, word, top_k, prefix_bytes, outgoing, *, structural=False):
        """Rank a pre-scanned graph, keeping partials behind known paths."""
        # Structural queries need only fully known, multi-piece paths,
        # regardless of their score or rank among single-piece analyses.
        n = len(word)
        allow_partial = self.allow_unknown_span and not structural
        # (position, piece count, used_unknown) -> best k paths. The
        # used_unknown dimension is always present; with the flag off no
        # unknown edge is ever generated, so paths are unchanged.
        states: dict[tuple[int, int, bool],
                     list[tuple[float, tuple[tuple[int, int, _Entry], ...]]]] = {
            (0, 0, False): [(0.0, ())]
        }
        for pos in range(n):
            for count in range(self.max_parts):
                for used_unknown in ((False, True) if allow_partial else (False,)):
                    partials = states.get((pos, count, used_unknown), ())
                    if not partials:
                        continue
                    edges = outgoing[pos]
                    if allow_partial and not used_unknown:
                        edges = list(edges)
                        # One unknown span, never the whole word: a partial
                        # analysis must contain a known piece as well, which
                        # the completion filter below enforces via count.
                        for end in range(pos + self.unknown_min_length, n + 1):
                            if end < n and (not outgoing[end] or count + 1 == self.max_parts):
                                continue
                            if pos == 0 and end == n:
                                continue
                            edges.append((end, _Entry(
                                "", word[pos:end], 1.0, "", "unknown_span")))
                    for end, entry in edges:
                        is_unknown = entry.edit == "unknown_span"
                        for score, path in partials:
                            if is_unknown:
                                new_score = score - (
                                    self.unknown_span_penalty
                                    + self.unknown_span_per_char * (end - pos))
                            else:
                                new_score = score + math.log1p(entry.frequency)
                            # Preserve the historical float operation order.
                            if count:
                                new_score -= self.split_penalty
                            elif end == n:
                                new_score += self.whole_bonus
                            if entry.linker:
                                new_score -= self.linker_penalty
                            if entry.edit and not is_unknown:
                                new_score -= self.edit_penalty
                            candidate = (new_score, path + ((pos, end, entry),))
                            key = (end, count + 1, used_unknown or is_unknown)
                            bucket = states.setdefault(key, [])
                            bucket.append(candidate)
                            bucket.sort(key=self._key)
                            del bucket[top_k:]
        complete, partial = [], []
        for count in range(2 if structural else 1, self.max_parts + 1):
            complete.extend(states.get((n, count, False), ()))
            if count >= 2:
                partial.extend(states.get((n, count, True), ()))
        complete.sort(key=self._key)
        complete.extend(sorted(partial, key=self._key))
        final: list[CompoundAnalysis] = []
        seen: set[tuple] = set()
        for score, path in complete:
            # Keep the fallback as an alternative even when a lexical analysis exists.
            if not structural and score < self.unknown_score:
                continue
            pieces = tuple(CompoundPiece(entry.surface, entry.lexeme or None,
                                         a, b, prefix_bytes[a], prefix_bytes[b],
                                         entry.linker, entry.edit)
                           for a, b, entry in path)
            fingerprint = tuple((p.start, p.end, p.lexeme, p.linker, p.edit) for p in pieces)
            if fingerprint in seen:
                continue
            seen.add(fingerprint)
            status = ("partial" if any(p.lexeme is None for p in pieces)
                      else "recognized")
            final.append(CompoundAnalysis(word, pieces, score, status))
            if len(final) >= top_k:
                break
        if structural:
            return tuple(final)
        if len(final) < top_k:
            unknown = CompoundAnalysis(word, (CompoundPiece(word, None, 0, n, 0,
                                                            prefix_bytes[-1]),),
                                       self.unknown_score, "unknown")
            final.append(unknown)
        # In opt-in mode retain the same tier and tie order used to prune.
        if not self.allow_unknown_span:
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
        if self.structural_abstention and whole is not None and compound is None:
            offsets = [0]
            for char in word:
                offsets.append(offsets[-1] + len(char.encode("utf-8")))
            outgoing = [self._edges(word, i) for i in range(len(word))]
            candidates = self._rank_paths(word, 1, offsets, outgoing, structural=True)
            compound = next(iter(candidates), None)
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

    def decide_contract(self, word: str, *, top_k: int = 3,
                        language: str | None = None):
        """``decide()`` adapted into the representation contract (A6).

        Returns ``(SourceText, Decision)`` from
        ``tokenizer_engine.contract``. Additive: ``decide()`` semantics,
        ranking and scores are unchanged; the score is labelled
        ``log_weight``, never a probability. Provenance carries a config
        fingerprint covering flags, penalties and the caller lexicon, so
        payloads from different configurations are distinguishable.
        """
        from .contract import (
            Provenance, decision_from_compound, fingerprint_config)

        if self._contract_fingerprint is None:
            lexicon = fingerprint_config(
                {f"lexicon:{name}": weight
                 for name, weight in self._whole_weights.items()})
            self._contract_fingerprint = fingerprint_config(
                {**self._config, "lexicon_sha256": lexicon})
        provenance = Provenance(
            origin="derived", source_id="caller_lexicon",
            producer="tokenizer_engine.compounds.CompoundTokenizer",
            config_fingerprint=self._contract_fingerprint)
        return decision_from_compound(
            self.decide(word, top_k=top_k), language=language,
            provenance=provenance)
