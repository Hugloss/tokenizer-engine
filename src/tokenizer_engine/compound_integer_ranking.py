"""Versioned integer-additive compound ranking and a reusable lexical edge lattice.

The score is exact only for an explicitly quantized log-weight objective.
It is not the historical floating-point EXP008 scorer or an LM probability.
"""

from dataclasses import dataclass, replace
import hashlib
import json
import math
from types import MappingProxyType

from .compounds import CompoundTokenizer, CompoundPiece, CompoundAnalysis, CompoundDecision


@dataclass(frozen=True)
class ScoringProfile:
    """Immutable quantized ranking objective, penalties and identity."""
    digits: int
    scale: int
    split_penalty: int
    linker_penalty: int
    edit_penalty: int
    whole_bonus: int
    unknown_score: int
    max_parts: int
    max_word_length: int
    fingerprint: str
    compiled_entry_weights: tuple[tuple[str, str, float, str, str, int], ...]


@dataclass(frozen=True)
class LexicalEdge:
    """Original source substring and precomputed exact-integer lexical gain."""
    start: int
    end: int
    surface: str
    lexeme: str
    linker: str
    edit: str
    integer_gain: int
    integer_transition_gain: int  # precomputed gain minus linker/edit penalties


@dataclass(frozen=True)
class CompiledCompoundLattice:
    """One UTF-8 word's reusable immutable lexical edges, no token IDs yet."""
    word: str
    word_sha256: str
    byte_offsets: tuple[int, ...]
    edges: tuple[tuple[LexicalEdge, ...], ...]
    edge_count: int
    profile_fingerprint: str


@dataclass(frozen=True)
class IntegerRankedCompound:
    """Reversible lexical hypothesis with comparable integer score."""
    analysis: CompoundAnalysis
    integer_score: int
    scale: int


@dataclass(frozen=True)
class IntegerCompoundSnapshot:
    """One quantized full-rank DP retained for unlimited downstream slices.

    This is an immutable result, not a global cache. Lexicon/score changes
    require a newly compiled ranker and snapshot.
    """
    lattice: CompiledCompoundLattice
    ranked: tuple[IntegerRankedCompound, ...]
    full_decision: CompoundDecision

    def rank_top_k(self, top_k: int = 1) -> tuple[IntegerRankedCompound, ...]:
        if type(top_k) is not int or not 1 <= top_k <= 16:
            raise ValueError('top_k must be in 1..16')
        return self.ranked[:top_k]

    def decision_top_k(self, top_k: int = 3) -> CompoundDecision:
        if type(top_k) is not int or not 1 <= top_k <= 16:
            raise ValueError('top_k must be in 1..16')
        return replace(self.full_decision,
                       alternatives=tuple(item.analysis for item in self.ranked[:top_k]))


class StableCompoundRanker:
    """Separate integer-scored algorithm; does not modify old float DP.

    Compiles each lexicon-entry log weight once, matching the original lexical
    candidates, linker edits, penalty *roles*, and max_parts. 
    Quantization may change near-ties or choices versus historical scores.
    """

    def __init__(self, splitter: CompoundTokenizer, *, digits: int = 12):
        if not isinstance(splitter, CompoundTokenizer):
            raise TypeError('splitter must be a CompoundTokenizer')
        if type(digits) is not int or not 6 <= digits <= 15:
            raise ValueError('digits must be in 6..15')
        scale = 10 ** digits
        entries = []
        nodes = [splitter._root]
        while nodes:
            node = nodes.pop()
            entries.extend(node.entries)
            nodes.extend(node.children.values())
        weights = {entry: round(math.log1p(entry.frequency) * scale) for entry in entries}
        public_entries = tuple(sorted(
            (e.lexeme, e.surface, e.frequency, e.linker, e.edit, weights[e])
            for e in weights
        ))
        settings = {
            'digits': digits,
            'split_penalty': round(splitter.split_penalty * scale),
            'linker_penalty': round(splitter.linker_penalty * scale),
            'edit_penalty': round(splitter.edit_penalty * scale),
            'whole_bonus': round(splitter.whole_bonus * scale),
            'unknown_score': round(splitter.unknown_score * scale),
            'max_parts': splitter.max_parts,
            'max_word_length': splitter.max_word_length,
            'entries': public_entries,
        }
        digest = hashlib.sha256(json.dumps(settings, ensure_ascii=False,
            sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')).hexdigest()
        self.profile = ScoringProfile(digits, scale, settings['split_penalty'],
            settings['linker_penalty'], settings['edit_penalty'], settings['whole_bonus'],
            settings['unknown_score'], splitter.max_parts, splitter.max_word_length,
            digest, public_entries)
        self._splitter = splitter
        self._integer_gains = MappingProxyType(weights)

    def compile_word(self, word: str, *, max_edges: int = 200000) -> CompiledCompoundLattice:
        """Scan source trie exactly once per word, exposing all edges."""
        if type(word) is not str:
            raise TypeError('word must be a string')
        if len(word) > self.profile.max_word_length:
            raise ValueError('word exceeds configured length limit')
        if type(max_edges) is not int or max_edges < 1:
            raise ValueError('max_edges must be a positive integer')
        try:
            raw = word.encode('utf-8')
        except UnicodeEncodeError as exc:
            raise ValueError('word must have valid Unicode scalar values') from exc
        offsets = [0]
        for char in word:
            offsets.append(offsets[-1] + len(char.encode('utf-8')))
        match_edges = []
        edge_count = 0
        for start in range(len(word)):
            outgoing = []
            for end, entry in self._splitter._edges(word, start):
                gain = self._integer_gains.get(entry)
                if gain is None:
                    raise ValueError('lexicon entries changed since ranker compilation')
                surface = word[start:end]
                if surface != entry.surface:
                    raise ValueError('source lexical edge does not match surface')
                transition_gain = (gain
                    - (self.profile.linker_penalty if entry.linker else 0)
                    - (self.profile.edit_penalty if entry.edit else 0))
                outgoing.append(LexicalEdge(start, end, surface, entry.lexeme,
                                            entry.linker, entry.edit, gain,
                                            transition_gain))
                edge_count += 1
                if edge_count > max_edges:
                    raise ValueError('budget_exceeded: compound matching edges')
            match_edges.append(tuple(outgoing))
        match_edges.append(())
        return CompiledCompoundLattice(word, hashlib.sha256(raw).hexdigest(),
                                      tuple(offsets), tuple(match_edges), edge_count,
                                      self.profile.fingerprint)

    def _require_lattice(self, lattice: CompiledCompoundLattice) -> None:
        if not isinstance(lattice, CompiledCompoundLattice):
            raise TypeError('compiled compound lattice is required')
        if lattice.profile_fingerprint != self.profile.fingerprint:
            raise ValueError('compiled lattice/profile fingerprint mismatch')
        if len(lattice.edges) != len(lattice.word) + 1 or len(lattice.byte_offsets) != len(lattice.edges):
            raise ValueError('invalid compiled lattice structure')
        if hashlib.sha256(lattice.word.encode('utf-8')).hexdigest() != lattice.word_sha256:
            raise ValueError('lattice word fingerprint mismatch')

    @staticmethod
    def _path_key(item):
        score, path = item
        return (-score, len(path), tuple((e.start,e.end,e.lexeme,e.linker,e.edit)
                                          for e in path))

    def rank_compiled(self, lattice: CompiledCompoundLattice, *, top_k: int = 1,
                      max_updates: int = 1000000) -> tuple[IntegerRankedCompound, ...]:
        """Exact top-k DP *for this quantized integer objective*.

        Each (position, count) shares all future suffixes; exact integer
        addition preserves both score and canonical lexical tie order.
        """
        self._require_lattice(lattice)
        if type(top_k) is not int or not 1 <= top_k <= 16:
            raise ValueError('top_k must be in 1..16')
        if type(max_updates) is not int or max_updates < 1:
            raise ValueError('max_updates must be positive integer')
        word, n, p = lattice.word, len(lattice.word), self.profile
        if not n:
            empty = CompoundAnalysis('', (), 0.0, 'empty')
            return (IntegerRankedCompound(empty, 0, p.scale),)
        states = {(0,0): [(0,())]}
        updates = 0
        for start in range(n):
            for count in range(p.max_parts):
                prefixes = states.get((start,count), ())
                for edge in lattice.edges[start]:
                    for old_score, old_path in prefixes:
                        updates += 1
                        if updates > max_updates:
                            raise ValueError('budget_exceeded: compound DP candidates')
                        score = old_score + edge.integer_transition_gain
                        if count:
                            score -= p.split_penalty
                        elif edge.end == n:
                            score += p.whole_bonus
                        bucket = states.setdefault((edge.end,count+1), [])
                        bucket.append((score, old_path + (edge,)))
                        bucket.sort(key=self._path_key)
                        del bucket[top_k:]
        complete = []
        for count in range(1,p.max_parts+1):
            complete.extend(states.get((n,count), ()))
        complete.sort(key=self._path_key)
        ranked = []
        seen = set()
        for score,path in complete:
            if score < p.unknown_score:
                continue
            fingerprint = tuple((e.start,e.end,e.lexeme,e.linker,e.edit) for e in path)
            if fingerprint in seen:
                continue
            seen.add(fingerprint)
            pieces = tuple(CompoundPiece(e.surface, e.lexeme, e.start, e.end,
                                lattice.byte_offsets[e.start], lattice.byte_offsets[e.end],
                                e.linker, e.edit) for e in path)
            analysis = CompoundAnalysis(word,pieces,score/p.scale,'recognized')
            if not analysis.verify_round_trip():
                raise ValueError('compiled lexical analysis does not reconstruct source')
            ranked.append(IntegerRankedCompound(analysis,score,p.scale))
            if len(ranked) >= top_k:
                break
        if len(ranked) < top_k:
            unknown = CompoundAnalysis(word,(CompoundPiece(word,None,0,n,0,
                                lattice.byte_offsets[-1]),),p.unknown_score/p.scale,'unknown')
            ranked.append(IntegerRankedCompound(unknown,p.unknown_score,p.scale))
        ranked.sort(key=lambda r:(-r.integer_score,
                    r.analysis.status == 'unknown',  # do not displace equal-score recognized paths
                    len(r.analysis.pieces),
                    tuple((e.start,e.end,e.lexeme or '',e.linker,e.edit)
                          for e in r.analysis.pieces)))
        return tuple(ranked[:top_k])

    def rank(self, word: str, *, top_k: int = 1) -> tuple[IntegerRankedCompound, ...]:
        return self.rank_compiled(self.compile_word(word),top_k=top_k)

    def _decision_from_ranked(self, lattice: CompiledCompoundLattice,
                              ranked: tuple[IntegerRankedCompound, ...],
                              *, top_k: int) -> CompoundDecision:
        if type(top_k) is not int or not 1 <= top_k <= 16:
            raise ValueError('top_k must be in 1..16')
        suggested = ranked[0].analysis
        word = lattice.word
        whole = None
        if word:
            matching = next((e for e in lattice.edges[0]
                if e.end == len(word) and e.lexeme == word and not e.linker and not e.edit),None)
            if matching is not None:
                score = matching.integer_gain + self.profile.whole_bonus
                whole = CompoundAnalysis(word,(CompoundPiece(word,word,0,len(word),0,
                           lattice.byte_offsets[-1]),),score/self.profile.scale,'recognized')
        compound = next((x.analysis for x in ranked if x.analysis.is_compound),None)
        clash = whole is not None and compound is not None
        return CompoundDecision(word,whole if clash else suggested,suggested,
             tuple(x.analysis for x in ranked[:top_k]),whole,
             compound if clash else None,clash,'whole_word_vs_compound' if clash else 'none')

    def decide_compiled(self, lattice: CompiledCompoundLattice, *, top_k: int = 3) -> CompoundDecision:
        """Return existing downstream decision type, retaining original bytes."""
        if type(top_k) is not int or not 1 <= top_k <= 16:
            raise ValueError('top_k must be in 1..16')
        return self._decision_from_ranked(lattice,self.rank_compiled(lattice,top_k=16),top_k=top_k)

    def prepare_compiled(self, lattice: CompiledCompoundLattice) -> IntegerCompoundSnapshot:
        """One integer DP for every downstream rank/decision depth."""
        ranked = self.rank_compiled(lattice,top_k=16)
        decision = self._decision_from_ranked(lattice,ranked,top_k=16)
        return IntegerCompoundSnapshot(lattice,ranked,decision)

    def prepare(self, word: str) -> IntegerCompoundSnapshot:
        """Compile lexical source edges once and run full-rank integer DP once."""
        return self.prepare_compiled(self.compile_word(word))
