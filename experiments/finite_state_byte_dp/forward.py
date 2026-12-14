"""Finite-state exact byte-string likelihood with reusable immutable byte lattices.

This specialized experimental method does not apply to a model whose hidden
state depends on unbounded token history. It never uses future tokens as a
causal model input, and includes the EOS probability explicitly.
"""

from dataclasses import dataclass
import math
from typing import Mapping

from tokenizer_engine.utf8 import encode_utf8


def _logadd(x: float, y: float) -> float:
    if x == -math.inf:
        return y
    if y == -math.inf:
        return x
    hi, lo = (x, y) if x >= y else (y, x)
    return hi + math.log1p(math.exp(lo - hi))


def _logsum(values) -> float:
    values = tuple(values)
    if not values:
        return -math.inf
    peak = max(values)
    if peak == -math.inf:
        return peak
    return peak + math.log(math.fsum(math.exp(v - peak) for v in values))


@dataclass(frozen=True)
class ByteMatchLattice:
    target: bytes
    token_ids: tuple[int, ...]
    pieces: tuple[bytes, ...]
    # Edges are (index-in-token-IDs, next byte position). No zero-length edges.
    edges: tuple[tuple[tuple[int, int], ...], ...]
    exact_path_count: int
    edge_count: int


def compile_byte_lattice(text: str, vocabulary: Mapping[int, bytes], *, max_bytes: int = 1024,
                         max_edges: int = 200000) -> ByteMatchLattice:
    """Public byte-matching source of truth; reusable across state models."""
    if not isinstance(vocabulary, Mapping) or not vocabulary:
        raise ValueError('nonempty vocabulary required')
    if type(max_bytes) is not int or not 1 <= max_bytes <= 1_000_000:
        raise ValueError('invalid byte budget')
    if type(max_edges) is not int or max_edges < 1:
        raise ValueError('invalid lattice edge budget')
    raw = bytes(encode_utf8(text).ids)
    if len(raw) > max_bytes:
        raise ValueError('budget_exceeded: byte-string length')
    ids = tuple(sorted(vocabulary))
    if any(type(token_id) is not int or type(vocabulary[token_id]) is not bytes or
           len(vocabulary[token_id]) == 0 for token_id in ids):
        raise ValueError('invalid token ID or empty/nonbytes token piece')
    pieces = tuple(vocabulary[token_id] for token_id in ids)
    edges = []
    num_edges = 0
    for pos in range(len(raw) + 1):
        candidates = tuple((index, pos + len(piece)) for index, piece in enumerate(pieces)
                           if pos < len(raw) and raw.startswith(piece, pos))
        num_edges += len(candidates)
        if num_edges > max_edges:
            raise ValueError('budget_exceeded: matching token edges')
        edges.append(candidates)
    ways = [0] * (len(raw) + 1)
    ways[0] = 1
    for pos in range(len(raw)):
        for _, end in edges[pos]:
            ways[end] += ways[pos]
    return ByteMatchLattice(raw, ids, pieces, tuple(edges), ways[-1], num_edges)


@dataclass(frozen=True)
class FiniteStateModel:
    states: tuple[int, ...]
    initial_state_index: int
    token_ids: tuple[int, ...]
    eos: int
    logprob_by_state: tuple[tuple[float, ...], ...]  # tokens + EOS in final column
    transition_by_state: tuple[tuple[int, ...], ...]  # state indices, for tokens only


def compile_state_model(lattice: ByteMatchLattice, states: tuple[int, ...],
                        initial_state: int, eos: int,
                        log_probs: Mapping[int, Mapping[int, float]],
                        transitions: Mapping[tuple[int, int], int],
                        *, max_cells: int = 100000) -> FiniteStateModel:
    """Public normalized per-state distributions and transitions compiled once.

    Compiled matrices are immutable tuples, so downstream callers can inspect
    the exact model used without invoking predictors in a hidden callback.
    """
    if not isinstance(lattice, ByteMatchLattice):
        raise ValueError('compiled lattice required')
    if not isinstance(states, tuple) or not states or len(set(states)) != len(states) or any(type(s) is not int for s in states):
        raise ValueError('states must be a nonempty tuple of unique integer IDs')
    if type(initial_state) is not int or initial_state not in states:
        raise ValueError('initial state not declared')
    if type(eos) is not int or eos in lattice.token_ids:
        raise ValueError('EOS must be distinct from token IDs')
    if type(max_cells) is not int or max_cells <= 0 or (len(lattice.target) + 1) * len(states) > max_cells:
        raise ValueError('budget_exceeded: byte-state cells')
    if not isinstance(log_probs, Mapping) or set(log_probs) != set(states):
        raise ValueError('missing or extra state distributions')
    expected = (*lattice.token_ids, eos)
    pos = {state: idx for idx, state in enumerate(states)}
    frozen_rows = []
    frozen_transitions = []
    for state in states:
        values = log_probs[state]
        if not isinstance(values, Mapping) or set(values) != set(expected):
            raise ValueError('incomplete next-token+EOS distribution')
        row = []
        for token_id in expected:
            value = values[token_id]
            if type(value) not in (int,float):
                raise ValueError('log probability must be real')
            value = float(value)
            if math.isnan(value) or value == math.inf or value > 0:
                raise ValueError('invalid log probability')
            row.append(value)
        if not math.isclose(math.fsum(math.exp(v) for v in row), 1.0, rel_tol=1e-10, abs_tol=1e-12):
            raise ValueError('probabilities do not sum to one')
        frozen_rows.append(tuple(row))
        output = []
        for token_id in lattice.token_ids:
            destination = transitions.get((state,token_id),None)
            if destination not in pos or type(destination) is not int:
                raise ValueError('missing or invalid finite-state transition')
            output.append(pos[destination])
        frozen_transitions.append(tuple(output))
    if not isinstance(transitions, Mapping) or set(transitions) != {
        (state, token_id) for state in states for token_id in lattice.token_ids}:
        raise ValueError('missing or unexpected transition')
    return FiniteStateModel(states, pos[initial_state], lattice.token_ids,
                            eos, tuple(frozen_rows), tuple(frozen_transitions))


@dataclass(frozen=True)
class ForwardScore:
    target_byte_count: int
    exact_path_count: int
    exact_log_probability: float
    exact_bits_per_byte: float | None
    unique_reachable_state_positions: int
    evaluated_state_edges: int
    reusable_byte_match_edges: int


def score_bytes_forward(lattice: ByteMatchLattice, model: FiniteStateModel) -> ForwardScore:
    """Exact finite-state marginal with EOS and all byte-exact paths."""
    if not isinstance(lattice, ByteMatchLattice) or not isinstance(model, FiniteStateModel):
        raise ValueError('compiled lattice and finite-state model required')
    if lattice.token_ids != model.token_ids:
        raise ValueError('compiled model/lattice vocabulary mismatch')
    n, m = len(lattice.target), len(model.states)
    mass = [[-math.inf] * m for _ in range(n+1)]
    mass[0][model.initial_state_index] = 0.
    cells = evaluated = 0
    for pos in range(n+1):
        for state in range(m):
            value = mass[pos][state]
            if value == -math.inf:
                continue
            cells += 1
            for token_index, end in lattice.edges[pos]:
                evaluated += 1
                dest = model.transition_by_state[state][token_index]
                new_logp = value + model.logprob_by_state[state][token_index]
                mass[end][dest] = _logadd(mass[end][dest], new_logp)
    final = _logsum(mass[-1][state] + model.logprob_by_state[state][-1]
                    for state in range(m))
    bpb = -final / math.log(2) / n if n else None
    return ForwardScore(n, lattice.exact_path_count, final, bpb, cells,
                        evaluated, lattice.edge_count)
