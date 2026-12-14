"""Compile reusable compound lexical evidence without an unused first ranking.

Opt-in EXP022 source-only compiler. The immutable source has **no ranked
hypotheses**. Consumers explicitly pass it to the already frozen EXP020 exact
policy reranker. The EXP018/020 source code and historical receipts are unchanged.

All lexical frequencies and lexical provenance belong to the caller. The source
is not authenticated, and the result is not a trained tokenizer or word sense.
"""

from dataclasses import dataclass
import math

from .compounds import CompoundTokenizer
from .stable_compound_rank import (
    CompiledStableCompoundRanking,
    StableCompoundEdge,
    score_float_units,
)
from .policy_lattice_rerank import (
    CompoundScorePolicy,
    rerank_compiled_lexical_lattice,
)
from .utf8 import encode_utf8


@dataclass(frozen=True)
class CompiledLexicalSource:
    """One immutable lexical edge graph, deliberately without eager ranking.

    Invariants are checked once when constructed. Validation uses only retained
    edges; it does not query any tokenizer again or recompute logarithms.
    The public constructor cannot establish the *provenance* of caller data.
    """

    word: str
    source_edges: tuple[tuple[StableCompoundEdge, ...], ...]
    source_edge_count: int
    byte_offsets: tuple[int, ...]

    def __post_init__(self) -> None:
        if type(self.word) is not str:
            raise TypeError("source word must be a plain string")
        expected_offsets = encode_utf8(self.word).codepoint_byte_offsets
        if type(self.byte_offsets) is not tuple or self.byte_offsets != expected_offsets:
            raise ValueError("source has incorrect UTF-8 byte offsets")
        if type(self.source_edges) is not tuple or len(self.source_edges) != len(self.word) + 1:
            raise ValueError("source has inconsistent edge dimensions")
        if type(self.source_edge_count) is not int or self.source_edge_count < 0:
            raise ValueError("source has invalid edge accounting")
        actual_count = 0
        for pos, group in enumerate(self.source_edges):
            if type(group) is not tuple or (pos == len(self.word) and group):
                raise ValueError("source has malformed terminal or edge group")
            previous = None
            for edge in group:
                if (type(edge) is not StableCompoundEdge
                        or type(edge.start) is not int or edge.start != pos
                        or type(edge.end) is not int or not pos < edge.end <= len(self.word)
                        or type(edge.surface) is not str or self.word[pos:edge.end] != edge.surface
                        or type(edge.lexeme) is not str or not edge.lexeme
                        or type(edge.linker) is not str or type(edge.edit) is not str
                        or type(edge.frequency) not in (int, float)
                        or not math.isfinite(edge.frequency) or edge.frequency <= 0
                        or type(edge.atomic_score_units) is not int):
                    raise ValueError("source has malformed lexical edge")
                key = (edge.end, edge.lexeme, edge.linker, edge.edit, edge.surface)
                if previous is not None and key < previous:
                    raise ValueError("source lexical edges are not ordered")
                previous = key
                actual_count += 1
        if actual_count != self.source_edge_count:
            raise ValueError("source edge count differs from retained graph")


def compile_compound_lexical_source(
    splitter: CompoundTokenizer, word: str, *, max_edges: int = 50_000
) -> CompiledLexicalSource:
    """Scan original lexical candidates once; perform **no ranking DP**.

    The same complete lexical graph and rounded binary64 atomic contributions
    as the frozen EXP018 compiler are retained. The final empty edge group is
    explicit, as in EXP018. No global cache or language normalization.
    """
    if not isinstance(splitter, CompoundTokenizer):
        raise TypeError("splitter must be an existing CompoundTokenizer")
    if type(word) is not str:
        raise TypeError("word must be a plain string")
    if type(max_edges) is not int or not 1 <= max_edges <= 10_000_000:
        raise ValueError("max_edges must be an integer in 1..10000000")
    if len(word) > splitter.max_word_length:
        raise ValueError("word exceeds configured length limit")
    offsets = encode_utf8(word).codepoint_byte_offsets
    if not word:
        return CompiledLexicalSource("", ((),), 0, offsets)

    outgoing = []
    edge_count = 0
    for pos in range(len(word)):
        entries = []
        for end, entry in splitter._edges(word, pos):
            if (type(end) is not int or not pos < end <= len(word)
                    or word[pos:end] != entry.surface
                    or not isinstance(entry.lexeme, str) or not entry.lexeme
                    or type(entry.frequency) not in (int, float)
                    or not math.isfinite(entry.frequency) or entry.frequency <= 0):
                raise ValueError("invalid source lexical candidate edge")
            edge_count += 1
            if edge_count > max_edges:
                raise ValueError("budget_exceeded: compound candidate edges")
            entries.append(StableCompoundEdge(
                pos, end, entry.surface, entry.lexeme,
                entry.linker, entry.edit, entry.frequency,
                score_float_units(math.log1p(entry.frequency)),
            ))
        entries.sort(key=lambda edge: (
            edge.end, edge.lexeme, edge.linker, edge.edit, edge.surface,
        ))
        outgoing.append(tuple(entries))
    outgoing.append(())
    return CompiledLexicalSource(
        word, tuple(outgoing), edge_count, offsets,
    )


def rerank_lexical_source(
    source: CompiledLexicalSource,
    policy: CompoundScorePolicy,
    *,
    max_k: int = 16,
    max_updates: int = 1_000_000,
) -> CompiledStableCompoundRanking:
    """Apply the existing EXP020 exact reranker to a source-only snapshot.

    The historical scorer requires its original immutable rank-result type.
    Construct that compatible view **privately**, and never expose its empty
    rank as a completed result. The public return value is always the full
    EXP020-ranked result and obeys the identical update budgets.
    """
    if type(source) is not CompiledLexicalSource:
        raise TypeError("source must be CompiledLexicalSource")
    # Use the established EXP020 argument validation, ranking and tie logic.
    view = CompiledStableCompoundRanking(
        source.word, source.source_edges, (), source.source_edge_count,
        0, max_k, source.byte_offsets,
    )
    return rerank_compiled_lexical_lattice(
        view, policy, max_k=max_k, max_updates=max_updates,
    )
