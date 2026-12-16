"""Opt-in indexed comparison of existing character evidence."""
from dataclasses import dataclass, field
from math import fsum, sqrt
from types import MappingProxyType
from typing import Mapping

from .char_evidence import CompiledCharEvidence, PreparedCharQuery


@dataclass(frozen=True, repr=False)
class PreparedCharComparison:
    scores: tuple[float, ...]
    matching_documents: tuple[int, ...]

    def __getstate__(self):
        raise TypeError("comparison evidence must remain in caller memory")


@dataclass(frozen=True, repr=False)
class IndexedCharEvidence:
    _profile: CompiledCharEvidence = field(repr=False)
    _postings: Mapping[str, tuple[int, ...]] = field(repr=False)

    def __getstate__(self):
        raise TypeError("indexed lexical evidence must remain in caller memory")

    def prepare_comparison(self, query: PreparedCharQuery) -> PreparedCharComparison:
        """Reuse sorted weighted overlaps; preserve original document order."""
        profile = self._profile
        profile._checked_query(query)
        contributions: dict[int, list[float]] = {}
        for gram in sorted(query.grams):
            for index in self._postings.get(gram, ()):
                contributions.setdefault(index, []).append(profile._weights_sq[gram])
        scores = [0.0] * profile.documents
        if query.squared_norm > 0:
            for index, weights in contributions.items():
                norm = profile._norms_sq[index]
                if norm:
                    scores[index] = fsum(weights) / sqrt(query.squared_norm * norm)
        return PreparedCharComparison(tuple(scores), tuple(sorted(contributions)))


def compile_indexed_char_evidence(
    profile: CompiledCharEvidence, *, max_postings: int = 2_000_000
) -> IndexedCharEvidence:
    """Compile from derived TRAIN evidence without reading source text again."""
    if type(profile) is not CompiledCharEvidence:
        raise ValueError("compiled character evidence required")
    if type(max_postings) is not int or max_postings < 1:
        raise ValueError("positive postings budget required")
    postings: dict[str, list[int]] = {}
    count = 0
    for index in range(profile.documents):
        grams = profile.train_grams(index)
        count += len(grams)
        if count > max_postings:
            raise ValueError("postings budget exceeded")
        for gram in sorted(grams):
            postings.setdefault(gram, []).append(index)
    return IndexedCharEvidence(
        profile, MappingProxyType({g: tuple(ids) for g, ids in postings.items()})
    )
