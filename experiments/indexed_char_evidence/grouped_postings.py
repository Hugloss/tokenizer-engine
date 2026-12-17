"""Experimental exact grouped postings; no default changes."""
from dataclasses import dataclass
from math import fsum, sqrt
from types import MappingProxyType
from typing import Mapping
from tokenizer_engine.char_evidence import CompiledCharEvidence
from tokenizer_engine.indexed_char_evidence import PreparedCharComparison


@dataclass(frozen=True, repr=False)
class GroupedPostings:
    profile: CompiledCharEvidence
    groups: tuple[tuple[int, ...], ...]
    postings: Mapping[str, tuple[int, ...]]

    def __getstate__(self):
        raise TypeError("lexical evidence must remain in caller memory")

    def compare(self, query):
        self.profile._checked_query(query)
        weights = {}
        for gram in sorted(query.grams):
            ids = self.postings.get(gram)
            if ids:
                weight = self.profile._weights_sq[gram]
                for group in ids:
                    weights.setdefault(group, []).append(weight)
        scores = [0.0] * self.profile.documents
        matches = []
        for group, values in weights.items():
            docs = self.groups[group]
            norm = self.profile._norms_sq[docs[0]]
            score = (fsum(values) / sqrt(query.squared_norm * norm)
                     if query.squared_norm > 0 and norm else 0.0)
            for doc in docs:
                scores[doc] = score
            matches.extend(docs)
        return PreparedCharComparison(tuple(scores), tuple(sorted(matches)))


def compile_grouped_postings(profile, *, max_postings=2_000_000):
    if type(profile) is not CompiledCharEvidence:
        raise ValueError("compiled profile required")
    if type(max_postings) is not int or max_postings < 1:
        raise ValueError("positive postings budget required")
    grouped = {}
    count = 0
    for doc in range(profile.documents):
        grams = profile.train_grams(doc)
        if grams not in grouped:
            count += len(grams)
            if count > max_postings:
                raise ValueError("group postings budget exceeded")
            grouped[grams] = []
        grouped[grams].append(doc)
    postings = {}
    for group, grams in enumerate(grouped):
        for gram in sorted(grams):
            postings.setdefault(gram, []).append(group)
    return GroupedPostings(profile, tuple(tuple(ids) for ids in grouped.values()),
                           MappingProxyType({g: tuple(ids) for g, ids in postings.items()}))
