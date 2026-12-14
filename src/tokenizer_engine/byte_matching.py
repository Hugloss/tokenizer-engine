"""Reusable, immutable byte-vocabulary trie for *exact* lexical path matching.

This is an optional task-neutral method, not a trained tokenizer or a decoder.
Compile once and explicitly reuse the returned matcher across many strings.
Byte pieces need not themselves be valid UTF-8; the input text must be.
"""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

from .utf8 import encode_utf8


@dataclass(frozen=True)
class TrieNode:
    """Immutable public trie node; terminals are sorted token indices."""

    children: Mapping[int, int]
    terminals: tuple[int, ...]


@dataclass(frozen=True)
class ByteMatchGraph:
    """All exact byte paths, with edges sorted by token ID index."""

    target: bytes
    token_ids: tuple[int, ...]
    pieces: tuple[bytes, ...]
    edges: tuple[tuple[tuple[int, int], ...], ...]
    exact_path_count: int
    edge_count: int
    byte_transition_checks: int


@dataclass(frozen=True)
class CompiledByteMatcher:
    """Caller-owned, explicitly reusable, immutable source of token matches."""

    token_ids: tuple[int, ...]
    pieces: tuple[bytes, ...]
    nodes: tuple[TrieNode, ...]
    total_piece_bytes: int
    trie_transition_count: int

    def _walk(self, data: bytes, pos: int) -> tuple[tuple[tuple[int, int], ...], int]:
        """Walk only matching prefixes, not every piece in the vocabulary."""
        idx = 0
        offset = pos
        hits: list[tuple[int, int]] = []
        checks = 0
        while offset < len(data):
            checks += 1
            nxt = self.nodes[idx].children.get(data[offset])
            if nxt is None:
                break
            idx = nxt
            offset += 1
            hits.extend((token_idx, offset) for token_idx in self.nodes[idx].terminals)
        hits.sort(key=lambda pair: pair[0])
        return tuple(hits), checks

    def match_at(self, data: bytes, pos: int) -> tuple[tuple[int, int], ...]:
        """Public byte-offset matches, including duplicate pieces with distinct IDs."""
        if type(data) is not bytes:
            raise TypeError("match data must be exact immutable bytes")
        if type(pos) is not int or not 0 <= pos <= len(data):
            raise ValueError("position outside byte-string boundaries")
        matches, _ = self._walk(data, pos)
        return matches

    def match_lattice(self, text: str, *, max_bytes: int = 1024,
                      max_edges: int = 200_000) -> ByteMatchGraph:
        """Return public inspectable edges and exact path counts once per word.

        This operation uses the previously compiled trie, not an implicit
        global cache. It never silently truncates a large graph.
        """
        if type(max_bytes) is not int or not 1 <= max_bytes <= 1_000_000:
            raise ValueError("invalid byte budget")
        if type(max_edges) is not int or not 1 <= max_edges <= 100_000_000:
            raise ValueError("invalid edge budget")
        data = bytes(encode_utf8(text).ids)
        if len(data) > max_bytes:
            raise ValueError("budget_exceeded: byte-string length")
        edges: list[tuple[tuple[int, int], ...]] = []
        count = checks = 0
        for pos in range(len(data) + 1):
            matches, visited = self._walk(data, pos)
            count += len(matches)
            checks += visited
            if count > max_edges:
                raise ValueError("budget_exceeded: matching token edges")
            edges.append(matches)
        ways = [0] * (len(data) + 1)
        ways[0] = 1
        for pos in range(len(data)):
            for _, end in edges[pos]:
                ways[end] += ways[pos]
        return ByteMatchGraph(data, self.token_ids, self.pieces, tuple(edges),
                              ways[-1], count, checks)


def compile_byte_matcher(vocabulary: Mapping[int, bytes], *,
                         max_tokens: int = 1_000_000,
                         max_nodes: int = 2_000_000,
                         max_piece_bytes: int = 20_000_000) -> CompiledByteMatcher:
    """Build/validate the byte trie exactly once, publicly exposing its nodes.

    Token IDs, not byte pieces, are identities. Two IDs with identical pieces
    remain separate terminal edges, matching EXP013's frozen path semantics.
    """
    if not isinstance(vocabulary, Mapping) or not vocabulary:
        raise ValueError("a nonempty byte vocabulary mapping is required")
    if any(type(x) is not int or x <= 0 for x in (max_tokens, max_nodes, max_piece_bytes)):
        raise ValueError("invalid compiler resource budget")
    snapshot = tuple(vocabulary.items())
    if len(snapshot) > max_tokens:
        raise ValueError("budget_exceeded: vocabulary tokens")
    if any(type(key) is not int or type(piece) is not bytes or not piece
           for key, piece in snapshot):
        raise ValueError("token IDs must be integers with nonempty immutable byte pieces")
    sorted_entries = tuple(sorted(snapshot, key=lambda pair: pair[0]))
    total = sum(len(piece) for _, piece in sorted_entries)
    if total > max_piece_bytes:
        raise ValueError("budget_exceeded: vocabulary byte size")
    children: list[dict[int, int]] = [{}]
    terminals: list[list[int]] = [[]]
    for token_index, (_, piece) in enumerate(sorted_entries):
        node = 0
        for byte in piece:
            child = children[node].get(byte)
            if child is None:
                if len(children) >= max_nodes:
                    raise ValueError("budget_exceeded: trie nodes")
                child = len(children)
                children[node][byte] = child
                children.append({})
                terminals.append([])
            node = child
        terminals[node].append(token_index)
    nodes = tuple(TrieNode(MappingProxyType(dict(sorted(m.items()))), tuple(t))
                  for m, t in zip(children, terminals))
    return CompiledByteMatcher(tuple(k for k, _ in sorted_entries),
                               tuple(p for _, p in sorted_entries), nodes,
                               total, sum(len(node.children) for node in nodes))
