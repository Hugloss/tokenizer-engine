"""Re-rank one reviewed source lattice under multiple exact binary64 score policies.

The immutable source edges and their rounded binary64 atomic log score units
come from EXP018's public CompiledStableCompoundRanking. No lexical source
rescan, model fitting, normalization or global cache is performed here.
"""

from bisect import bisect_right
from dataclasses import dataclass
import math

from .compounds import CompoundTokenizer, CompoundPiece, CompoundAnalysis
from .stable_compound_rank import (
    CompiledStableCompoundRanking, ExactRankedCompound, StableCompoundEdge,
    DYADIC_DENOMINATOR, score_float_units,
)


@dataclass(frozen=True)
class CompoundScorePolicy:
    """Versioned finite score policy; no stored lexical data or hidden defaults."""

    max_parts: int = 8
    split_penalty: float = 2.0
    linker_penalty: float = 0.8
    edit_penalty: float = 0.5
    whole_bonus: float = 1.5
    unknown_score: float = 0.0

    def __post_init__(self):
        if type(self.max_parts) is not int or not 2 <= self.max_parts <= 8:
            raise ValueError('max_parts must be a plain integer in 2..8')
        for name in ('split_penalty', 'linker_penalty', 'edit_penalty',
                     'whole_bonus', 'unknown_score'):
            supplied = getattr(self, name)
            if type(supplied) not in (int, float):
                raise ValueError(f'{name} must be a plain finite number')
            try:
                value = float(supplied)
            except (OverflowError, ValueError) as exc:
                raise ValueError(f'{name} not representable as binary64') from exc
            if not math.isfinite(value) or (name != 'unknown_score' and value < 0):
                raise ValueError(f'invalid {name}')
            object.__setattr__(self, name, value)

    @classmethod
    def from_splitter(cls, splitter: CompoundTokenizer) -> 'CompoundScorePolicy':
        """Copy the *explicit* public numerical policy from an existing splitter."""
        if not isinstance(splitter, CompoundTokenizer):
            raise TypeError('expected CompoundTokenizer')
        return cls(splitter.max_parts, splitter.split_penalty,
                   splitter.linker_penalty, splitter.edit_penalty,
                   splitter.whole_bonus, splitter.unknown_score)


@dataclass(frozen=True)
class _PathState:
    key: tuple
    score_units: int
    path: tuple[StableCompoundEdge, ...]
    signature: tuple[tuple[int, int, str, str, str], ...]


def rerank_compiled_lexical_lattice(source: CompiledStableCompoundRanking,
                                    policy: CompoundScorePolicy, *,
                                    max_k: int = 16,
                                    max_updates: int = 1_000_000) -> CompiledStableCompoundRanking:
    """Reuse a frozen, *complete* lexical edge graph; exact stable policy rerank.

    Bounded bisect insertion caches each candidate's comparison key. The
    supplied source itself remains untouched and requires no lexical index.
    Caller must retain provenance of the original compiled source separately.
    """
    if type(source) is not CompiledStableCompoundRanking:
        raise TypeError('source must be an immutable EXP018 compiled lexical ranking')
    if type(policy) is not CompoundScorePolicy:
        raise TypeError('policy must be immutable CompoundScorePolicy')
    if type(max_k) is not int or not 1 <= max_k <= 16:
        raise ValueError('max_k must be a plain integer in 1..16')
    if type(max_updates) is not int or not 1 <= max_updates <= 100_000_000:
        raise ValueError('invalid max_updates budget')
    word, outgoing, offsets = source.word, source.source_edges, source.byte_offsets
    n = len(word)
    if len(outgoing) != n + 1 or len(offsets) != n + 1:
        raise ValueError('source lattice has inconsistent dimensions')
    if type(source.source_edge_count) is not int or source.source_edge_count < 0:
        raise ValueError('source lattice has invalid edge accounting')
    if not word:
        empty = CompoundAnalysis('', (), 0., 'empty')
        return CompiledStableCompoundRanking('', outgoing,
                                             (ExactRankedCompound(empty, 0),),
                                             source.source_edge_count, 0,
                                             max_k, offsets)

    split_units = score_float_units(policy.split_penalty)
    linker_units = score_float_units(policy.linker_penalty)
    edit_units = score_float_units(policy.edit_penalty)
    whole_units = score_float_units(policy.whole_bonus)
    unknown_units = score_float_units(policy.unknown_score)
    zero = _PathState((0, 0, ()), 0, (), ())
    states: dict[tuple[int, int], list[_PathState]] = {(0, 0): [zero]}
    keys: dict[tuple[int, int], list[tuple]] = {(0, 0): [zero.key]}
    count_updates = 0
    for pos in range(n):
        for count in range(policy.max_parts):
            partials = states.get((pos, count), ())
            if not partials:
                continue
            for edge in outgoing[pos]:
                # Frozen EXP018 source is type-checked, but callers may forge
                # dataclass objects; fail closed before using their offsets.
                if (type(edge) is not StableCompoundEdge or edge.start != pos
                        or type(edge.end) is not int or not pos < edge.end <= n
                        or word[pos:edge.end] != edge.surface
                        or type(edge.atomic_score_units) is not int):
                    raise ValueError('malformed compiled source candidate edge')
                edge_key = (edge.start, edge.end, edge.lexeme, edge.linker, edge.edit)
                for prefix in partials:
                    count_updates += 1
                    if count_updates > max_updates:
                        raise ValueError('budget_exceeded: compound rerank updates')
                    score = prefix.score_units + edge.atomic_score_units
                    if count:
                        score -= split_units
                    elif edge.end == n:
                        score += whole_units
                    if edge.linker:
                        score -= linker_units
                    if edge.edit:
                        score -= edit_units
                    path = prefix.path + (edge,)
                    signature = prefix.signature + (edge_key,)
                    key = (-score, count + 1, signature)
                    bucket_id = (edge.end, count + 1)
                    existing_keys = keys.setdefault(bucket_id, [])
                    if len(existing_keys) == max_k and key >= existing_keys[-1]:
                        continue
                    at = bisect_right(existing_keys, key)
                    existing_keys.insert(at, key)
                    existing_states = states.setdefault(bucket_id, [])
                    existing_states.insert(at, _PathState(key, score, path, signature))
                    if len(existing_keys) > max_k:
                        existing_keys.pop()
                        existing_states.pop()

    complete = [state for count in range(1, policy.max_parts + 1)
                for state in states.get((n, count), ())]
    complete.sort(key=lambda state: state.key)
    ranked = []
    seen: set[tuple[tuple[int, int, str, str, str], ...]] = set()
    for state in complete:
        if state.score_units < unknown_units:
            continue
        if state.signature in seen:
            continue
        seen.add(state.signature)
        pieces = tuple(CompoundPiece(edge.surface, edge.lexeme,
                                     edge.start, edge.end,
                                     offsets[edge.start], offsets[edge.end],
                                     edge.linker, edge.edit)
                       for edge in state.path)
        analysis = CompoundAnalysis(word, pieces,
                                    state.score_units / DYADIC_DENOMINATOR, 'recognized')
        ranked.append(ExactRankedCompound(analysis, state.score_units))
        if len(ranked) >= max_k:
            break
    if len(ranked) < max_k:
        fallback = CompoundAnalysis(word, (CompoundPiece(word, None, 0, n,
                                                         0, offsets[-1]),),
                                    policy.unknown_score, 'unknown')
        ranked.append(ExactRankedCompound(fallback, unknown_units))
    return CompiledStableCompoundRanking(word, outgoing, tuple(ranked),
                                         source.source_edge_count, count_updates,
                                         max_k, offsets)
