"""Opt-in bounded-key compound DP for path-dense lexical workloads (EXP027).

This implementation lives alongside (not inside) the historical default
CompoundTokenizer. Consumers choose the specialized class explicitly when
profiling shows many competing path extensions. Ordinary sparse, Unicode and
unknown-word analysis may regress; do not activate by default.

The subclass uses the same original lexicon trie, numerical scoring, status,
Unicode offsets, conservative inherited decide(), and all public result
types. It never keeps state beyond a single analyze() call or rescans sources.
The result tuples contain all independently inspectable lexical evidence.
"""

from bisect import bisect_right
import math

from .compounds import CompoundTokenizer, CompoundAnalysis, CompoundPiece


class BoundedCompoundTokenizer(CompoundTokenizer):
    """Explicit dense-ambiguity opt-in; maintains stable ranked per-state beams."""

    def analyze(self, word: str, *, top_k: int = 1) -> tuple[CompoundAnalysis, ...]:
        """Return 1..top_k distinct best analyses including safe unknown fallback.

        The top-k DP is exact for this additive score and per-state capacity:
        all prefixes ending at the same (position, component count) admit the
        same suffixes, so pruning below k cannot affect the global top k.
        """
        if self.allow_unknown_span:
            return super().analyze(word, top_k=top_k)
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

