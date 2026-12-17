"""Experimental scoring candidates; no timing, corpus generation or routing policy."""
from math import fsum, sqrt
from tokenizer_engine.indexed_char_evidence import PreparedCharComparison


def hoisted(indexed, query):
    profile = indexed._profile
    profile._checked_query(query)
    contributions = {}
    for gram in sorted(query.grams):
        ids = indexed._postings.get(gram, ())
        if ids:
            weight = profile._weights_sq[gram]
            for index in ids:
                contributions.setdefault(index, []).append(weight)
    scores = [0.0] * profile.documents
    if query.squared_norm > 0:
        for index, weights in contributions.items():
            norm = profile._norms_sq[index]
            if norm:
                scores[index] = fsum(weights) / sqrt(query.squared_norm * norm)
    return PreparedCharComparison(tuple(scores), tuple(sorted(contributions)))

