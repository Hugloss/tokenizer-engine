"""Opt-in, reusable stable compound ranking with exact binary64 additive scores.

This ranks the exact *stored IEEE-754 score contributions*, not real-number
logarithms. Caller-owned source lattice and ranking contain no hidden cache.
Existing CompoundTokenizer.analyze/decide semantics are never replaced.
"""

from bisect import bisect_right
from dataclasses import dataclass
import math

from .compounds import CompoundTokenizer, CompoundPiece, CompoundAnalysis
from .utf8 import encode_utf8

DYADIC_EXPONENT = 1074
DYADIC_DENOMINATOR = 1 << DYADIC_EXPONENT


def score_float_units(value: float | int) -> int:
    """Represent a finite binary64 score exactly as units of 2**-1074."""
    if type(value) not in (int, float):
        raise ValueError("score contribution must be a plain finite number")
    try:
        val = float(value)
    except (OverflowError, ValueError) as exc:
        raise ValueError("score contribution outside binary64 finite range") from exc
    if not math.isfinite(val):
        raise ValueError("score contribution must be finite")
    numerator, denominator = val.as_integer_ratio()
    exponent = denominator.bit_length() - 1
    if denominator != (1 << exponent) or exponent > DYADIC_EXPONENT:
        raise AssertionError("binary64 denominator is not a bounded power of two")
    return numerator << (DYADIC_EXPONENT - exponent)


@dataclass(frozen=True)
class StableCompoundEdge:
    start: int
    end: int
    surface: str
    lexeme: str
    linker: str
    edit: str
    frequency: float
    atomic_score_units: int


@dataclass(frozen=True)
class ExactRankedCompound:
    analysis: CompoundAnalysis
    score_units: int


@dataclass(frozen=True)
class CompiledStableCompoundRanking:
    """Immutable public candidate lattice + a single stable full-width rank."""
    word: str
    source_edges: tuple[tuple[StableCompoundEdge, ...], ...]
    ranked: tuple[ExactRankedCompound, ...]
    source_edge_count: int
    examined_updates: int
    max_k: int
    byte_offsets: tuple[int, ...]
    atomic_score_evaluations: int = 0  # source-edge scoring calls, not DP updates

    def ranked_top_k(self, k: int) -> tuple[ExactRankedCompound, ...]:
        if type(k) is not int or not 1 <= k <= self.max_k:
            raise ValueError("requested k must be 1..compiled max_k")
        return self.ranked[:k]

    def analysis_top_k(self, k: int) -> tuple[CompoundAnalysis, ...]:
        return tuple(candidate.analysis for candidate in self.ranked_top_k(k))


def _rank_key(item: tuple[int, tuple[StableCompoundEdge, ...]]):
    score, path = item
    return (-score, len(path), tuple((e.start, e.end, e.lexeme, e.linker, e.edit)
                                      for e in path))


def _as_float(score_units: int) -> float:
    # Python's long/long true division handles large balanced integers.
    return score_units / DYADIC_DENOMINATOR


def compile_stable_compound_rank(splitter: CompoundTokenizer, word: str, *,
                                 max_k: int = 16, max_edges: int = 50000,
                                 max_updates: int = 1000000,
                                 reuse_atomic_scores: bool = False,
                                 beam_strategy: str = "reference") -> CompiledStableCompoundRanking:
    """Compile a word once; exact-additive top-k is a prefix of one frozen list.

    A caller may use all public source_edges, score_units and byte_offsets
    without triggering additional lexical scans. No source global cache.
    """
    if not isinstance(splitter, CompoundTokenizer):
        raise TypeError("splitter must be an existing CompoundTokenizer")
    if type(word) is not str:
        raise TypeError("word must be a string")
    for key, value, ceiling in (("max_k", max_k, 16),
                                ("max_edges", max_edges, 10000000),
                                ("max_updates", max_updates, 100000000)):
        if type(value) is not int or not 1 <= value <= ceiling:
            raise ValueError(f"invalid {key} budget")
    if type(reuse_atomic_scores) is not bool:
        raise TypeError("reuse_atomic_scores must be a plain bool")
    if type(beam_strategy) is not str or beam_strategy not in ("reference", "ordered", "ordered_score_floor"):
        raise ValueError("beam_strategy must be reference, ordered or ordered_score_floor")
    if len(word) > splitter.max_word_length:
        raise ValueError("word exceeds configured length limit")
    original = encode_utf8(word)
    offsets = original.codepoint_byte_offsets
    if not word:
        empty = CompoundAnalysis("", (), 0., "empty")
        return CompiledStableCompoundRanking(word, ((),),
                                             (ExactRankedCompound(empty, 0),),
                                             0, 0, max_k, offsets)

    n = len(word)
    outgoing: list[tuple[StableCompoundEdge, ...]] = []
    edge_count = 0
    atomic_score_evaluations = 0
    units_by_frequency: dict[float, int] = {}  # local to THIS compilation
    for pos in range(n):
        entries = []
        for end, entry in splitter._edges(word, pos):
            if (type(end) is not int or not pos < end <= n or
                    word[pos:end] != entry.surface or
                    not isinstance(entry.lexeme, str) or not entry.lexeme or
                    type(entry.frequency) not in (int, float) or
                    not math.isfinite(entry.frequency) or entry.frequency <= 0):
                raise ValueError("invalid source lexical candidate edge")
            edge_count += 1
            if edge_count > max_edges:
                raise ValueError("budget_exceeded: compound candidate edges")
            # The exact atomic value depends only on the already-validated
            # positive frequency. Duplicate source edges can safely share its
            # log1p + dyadic conversion, without sharing candidate identities.
            if reuse_atomic_scores:
                units = units_by_frequency.get(entry.frequency)
                if units is None:
                    units = score_float_units(math.log1p(entry.frequency))
                    units_by_frequency[entry.frequency] = units
                    atomic_score_evaluations += 1
            else:
                units = score_float_units(math.log1p(entry.frequency))
                atomic_score_evaluations += 1
            entries.append(StableCompoundEdge(pos, end, entry.surface, entry.lexeme,
                                              entry.linker, entry.edit, entry.frequency,
                                              units))
        entries.sort(key=lambda e: (e.end, e.lexeme, e.linker, e.edit, e.surface))
        outgoing.append(tuple(entries))
    outgoing.append(())

    split_units = score_float_units(splitter.split_penalty)
    whole_units = score_float_units(splitter.whole_bonus)
    linker_units = score_float_units(splitter.linker_penalty)
    edit_units = score_float_units(splitter.edit_penalty)
    unknown_units = score_float_units(splitter.unknown_score)
    states: dict[tuple[int,int], list[tuple[int, tuple[StableCompoundEdge, ...]]]] = {
        (0, 0): [(0, ())]
    }
    # EXP039 opt-in: cache exact original path ordering keys only while the
    # state beam is live. A separate dictionary avoids changing the public
    # source graph and leaves the historical reference DP untouched.
    ordered = beam_strategy != "reference"
    score_floor = beam_strategy == "ordered_score_floor"
    rank_keys: dict[tuple[int, int], list[tuple]] = (
        {(0, 0): [_rank_key((0, ()))]} if ordered else {}
    )
    updates = 0
    for pos in range(n):
        for count in range(splitter.max_parts):
            partials = states.get((pos, count), ())
            if not partials:
                continue
            for edge in outgoing[pos]:
                for score, path in partials:
                    updates += 1
                    if updates > max_updates:
                        raise ValueError("budget_exceeded: compound DP expansions")
                    value = score + edge.atomic_score_units
                    if count:
                        value -= split_units
                    elif edge.end == n:
                        value += whole_units
                    if edge.linker:
                        value -= linker_units
                    if edge.edit:
                        value -= edit_units
                    state = (edge.end, count + 1)
                    if score_floor:
                        incumbent = states.get(state)
                        # EXP044: the primary exact key is descending score.
                        # A strictly lower exact score cannot enter a full
                        # ordered beam. EQUAL scores must still compare the
                        # complete original tie key and preserve stable order.
                        # Work/budget accounting above is not bypassed.
                        if (incumbent is not None and len(incumbent) == max_k
                                and value < incumbent[-1][0]):
                            continue
                    candidate = (value, path + (edge,))
                    bucket = states.setdefault(state, [])
                    if ordered:
                        # Python sort is stable: equal keys must land AFTER
                        # previous equally ranked entries, including at a full
                        # beam boundary. The original source candidate and the
                        # exact score are never altered by this bookkeeping.
                        keys = rank_keys.setdefault(state, [])
                        candidate_key = _rank_key(candidate)
                        insertion = bisect_right(keys, candidate_key)
                        if insertion < max_k:
                            bucket.insert(insertion, candidate)
                            keys.insert(insertion, candidate_key)
                            if len(bucket) > max_k:
                                bucket.pop()
                                keys.pop()
                    else:
                        bucket.append(candidate)
                        bucket.sort(key=_rank_key)
                        del bucket[max_k:]

    complete = [p for count in range(1, splitter.max_parts + 1)
                for p in states.get((n, count), ())]
    complete.sort(key=_rank_key)
    ranked: list[ExactRankedCompound] = []
    seen: set[tuple[tuple[int,int,str,str,str],...]] = set()
    for score, path in complete:
        if score < unknown_units:
            continue
        fingerprint = tuple((e.start, e.end, e.lexeme, e.linker, e.edit) for e in path)
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        pieces = tuple(CompoundPiece(e.surface, e.lexeme, e.start, e.end,
                                     offsets[e.start], offsets[e.end], e.linker, e.edit)
                       for e in path)
        analysis = CompoundAnalysis(word, pieces, _as_float(score), "recognized")
        ranked.append(ExactRankedCompound(analysis, score))
        if len(ranked) >= max_k:
            break
    if len(ranked) < max_k:
        unknown = CompoundAnalysis(word,
                                   (CompoundPiece(word, None, 0, n, 0, offsets[-1]),),
                                   splitter.unknown_score, "unknown")
        ranked.append(ExactRankedCompound(unknown, unknown_units))
    return CompiledStableCompoundRanking(word, tuple(outgoing), tuple(ranked),
                                         edge_count, updates, max_k, offsets,
                                         atomic_score_evaluations)
