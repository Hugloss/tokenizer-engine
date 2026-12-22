"""Explicit adaptive compound ranking from one lexical source scan (EXP028).

This is deliberately opt-in. The caller-supplied lexicon is scanned once per
word, before any DP work. Branch choice uses only counted original edges.
The immutable public evidence is available without asking the lexicon again.
No ML dependencies, trained lexicon, global cache, or model downloads.
"""

from bisect import bisect_right
from dataclasses import dataclass
import math

from .compounds import CompoundTokenizer, CompoundAnalysis, CompoundPiece


@dataclass(frozen=True)
class AdaptiveAnalysisEvidence:
    """One completed exact analysis with its original source-work diagnosis.

    `analyses` retains public lexical hypotheses, including complete UTF-8
    offsets, scoring and the unknown fallback. `source_edge_count` is the
    count of all source candidates seen in the single word scan, not the
    number of ultimately selected paths. Scores are not probabilities.
    """

    word: str
    analyses: tuple[CompoundAnalysis, ...]
    strategy: str           # "original" or "bounded"
    source_edge_count: int
    scanned_positions: int  # one _edges call per codepoint, including unreachable
    threshold: int          # frozen source edge admission threshold
    top_k: int


class AdaptiveCompoundTokenizer(CompoundTokenizer):
    """Choose one exact DP strategy based on edges enumerated once.

    The subclass inherits historical `decide`, including full-width 16-beam
    lexical collision detection and known-word protection.
    """

    def analyze(self, word: str, *, top_k: int = 1) -> tuple[CompoundAnalysis, ...]:
        """Return the original public result without an additional source scan."""
        return self.analyze_with_evidence(word, top_k=top_k).analyses

    def analyze_with_evidence(
        self, word: str, *, top_k: int = 1
    ) -> AdaptiveAnalysisEvidence:
        """Return exact ranked analyses and immutable strategy/cost evidence.

        No repeated lexical source traversal, second model/word pass or
        post-hoc strategy selection is performed. The strategy is determined
        only from the same complete outgoing edge graph the DP will consume.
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
        n = len(word)
        threshold = max(24, 2 * n)
        if not word:
            return AdaptiveAnalysisEvidence(
                word="", analyses=(CompoundAnalysis("", (), 0.0, "empty"),),
                strategy="original", source_edge_count=0,
                scanned_positions=0, threshold=threshold, top_k=top_k,
            )
        prefix_bytes = [0]
        for char in word:
            prefix_bytes.append(prefix_bytes[-1] + len(char.encode("utf-8")))
        assert prefix_bytes[-1] == len(original_bytes)

        # Match the historical source traversal precisely: one _edges()
        # callback per codepoint, with fast C-level list construction. Count
        # only the already retained graph groups; never rescan source data.
        outgoing = [self._edges(word, position) for position in range(n)]
        edge_count = sum(map(len, outgoing))
        if self.allow_unknown_span:
            return AdaptiveAnalysisEvidence(
                word=word, analyses=self._rank_paths(word, top_k, prefix_bytes, outgoing),
                strategy="original", source_edge_count=edge_count,
                scanned_positions=n, threshold=threshold, top_k=top_k,
            )
        if edge_count == 0:
            # There cannot be a recognized path when the lexical source
            # graph contains no edges. This is the exact original fallback.
            unknown = CompoundAnalysis(
                word, (CompoundPiece(word, None, 0, n, 0, len(original_bytes)),),
                self.unknown_score, "unknown",
            )
            return AdaptiveAnalysisEvidence(
                word=word, analyses=(unknown,), strategy="original",
                source_edge_count=0, scanned_positions=n,
                threshold=threshold, top_k=top_k,
            )

        dense = (top_k >= 4 and self.max_parts >= 3
                 and edge_count >= threshold)
        strategy = "bounded" if dense else "original"

        if dense:
            # Each state retains up to k ordered paths and their original full
            # comparison keys. Reusing these keys avoids sorting the entire bounded
            # bucket after *every* new lexical edge, without changing tie order.
            first = (0.0, ())
            states = {(0, 0): ([first], [self._key(first)])}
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
        else:
            # (position, number of recognized lexemes) -> best k paths
            states: dict[tuple[int, int], list[tuple[float, tuple[tuple[int, int, _Entry], ...]]]] = {
                (0, 0): [(0.0, ())]
            }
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
                            bucket.append(candidate)
                            bucket.sort(key=self._key)
                            del bucket[top_k:]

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
        return AdaptiveAnalysisEvidence(
            word=word, analyses=tuple(final[:top_k]),
            strategy=strategy, source_edge_count=edge_count,
            scanned_positions=n, threshold=threshold, top_k=top_k,
        )

