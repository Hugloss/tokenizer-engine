"""Opt-in state-local streaming rank promotion (EXP030).

Unlike global word-density selection, this runs the original lexical source
scan once and promotes only sufficiently competitive DP buckets to bounded-key insertion.
The original default, EXP027 bounded and EXP028 adaptive APIs are unchanged.
All derived performance diagnostics are opt-in and immutable.
"""

from bisect import bisect_right
from dataclasses import dataclass
import math

from .compounds import CompoundTokenizer, CompoundAnalysis, CompoundPiece


@dataclass(frozen=True)
class StreamingAnalysisEvidence:
    """Immutable original analyses and source/DP promotion diagnostics."""

    word: str
    analyses: tuple[CompoundAnalysis, ...]
    source_edge_count: int
    scanned_positions: int
    promoted_state_count: int
    top_k: int


class StreamingCompoundTokenizer(CompoundTokenizer):
    """Explicit local streaming ranking with a frozen promotion threshold."""

    def analyze(self, word: str, *, top_k: int = 1) -> tuple[CompoundAnalysis, ...]:
        """Retain the original public tuple without building diagnostic records."""
        return self._analyze_core(word, top_k=top_k)

    def analyze_with_evidence(self, word: str, *, top_k: int = 1
                              ) -> StreamingAnalysisEvidence:
        """Expose current analysis diagnostics without rescanning trie source."""
        return self._analyze_core(
            word, top_k=top_k, include_evidence=True,
        )

    def _analyze_core(self, word: str, *, top_k: int = 1,
                      include_evidence: bool = False):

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
            analyses = (CompoundAnalysis("", (), 0.0, "empty"),)
            return (StreamingAnalysisEvidence(
                word="", analyses=analyses,
                source_edge_count=0, scanned_positions=0,
                promoted_state_count=0, top_k=top_k,
            ) if include_evidence else analyses)
        n = len(word)
        prefix_bytes = [0]
        for char in word:
            prefix_bytes.append(prefix_bytes[-1] + len(char.encode("utf-8")))
        assert prefix_bytes[-1] == len(original_bytes)
        # (position, number of recognized lexemes) -> best k paths
        states: dict[tuple[int, int], list[tuple[float, tuple[tuple[int, int, _Entry], ...]]]] = {
            (0, 0): [(0.0, ())]
        }
        outgoing = [self._edges(word, i) for i in range(n)]
        if self.allow_unknown_span:
            analyses = self._rank_paths(word, top_k, prefix_bytes, outgoing)
            return (StreamingAnalysisEvidence(
                word=word, analyses=analyses,
                source_edge_count=sum(map(len, outgoing)), scanned_positions=n,
                promoted_state_count=0, top_k=top_k,
            ) if include_evidence else analyses)
        if not any(outgoing):
            # No lexical edge anywhere: the historical DP can only return
            # this original unknown fallback. No extra source traversal.
            analyses = (CompoundAnalysis(
                word, (CompoundPiece(word, None, 0, n, 0, len(original_bytes)),),
                self.unknown_score, "unknown",
            ),)
            return (StreamingAnalysisEvidence(
                word=word, analyses=analyses,
                source_edge_count=0, scanned_positions=n,
                promoted_state_count=0, top_k=top_k,
            ) if include_evidence else analyses)
        promoted_ranks = {}  # Only buckets reaching four live paths.
        for pos in range(n):
            for count in range(self.max_parts):
                partials = states.get((pos, count), ())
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
                        bucket = states.setdefault(key, [])
                        ranks = promoted_ranks.get(key)
                        if ranks is not None:
                            # Exact same stable key order as list.sort().
                            rank = self._key(candidate)
                            index = bisect_right(ranks, rank)
                            if index >= top_k:
                                continue
                            bucket.insert(index, candidate)
                            ranks.insert(index, rank)
                            if len(bucket) > top_k:
                                bucket.pop()
                                ranks.pop()
                        elif not bucket:
                            # One item is already ordered: avoid needless
                            # sorting and materializing its long path key.
                            bucket.append(candidate)
                        else:
                            bucket.append(candidate)
                            bucket.sort(key=self._key)
                            del bucket[top_k:]
                            if top_k >= 4 and len(bucket) >= 4:
                                # Transition exactly once per state; reuse
                                # already sorted keys for future competitors.
                                promoted_ranks[key] = [self._key(item)
                                                       for item in bucket]
        complete = []
        for count in range(1, self.max_parts + 1):
            complete.extend(states.get((n, count), ()))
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
        analyses = tuple(final[:top_k])
        if include_evidence:
            return StreamingAnalysisEvidence(
                word=word, analyses=analyses,
                source_edge_count=sum(map(len, outgoing)),
                scanned_positions=n,
                promoted_state_count=len(promoted_ranks),
                top_k=top_k,
            )
        return analyses

