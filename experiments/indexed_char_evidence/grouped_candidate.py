"""Experimental grouping; no production defaults changed."""
from math import fsum, sqrt
from tokenizer_engine.indexed_char_evidence import PreparedCharComparison


def compile_groups(profile):
    groups = {}
    for i in range(profile.documents):
        groups.setdefault(profile.train_grams(i), []).append(i)
    return tuple((grams, tuple(ids)) for grams, ids in groups.items())


def compare_groups(profile, groups, query):
    profile._checked_query(query)
    scores = [0.0] * profile.documents
    matches = []
    for grams, ids in groups:
        shared = query.grams & grams
        if not shared:
            continue
        matches.extend(ids)
        norm = profile._norms_sq[ids[0]]
        score = (fsum(profile._weights_sq[g] for g in sorted(shared))
                 / sqrt(query.squared_norm * norm)
                 if query.squared_norm > 0 and norm else 0.0)
        for i in ids:
            scores[i] = score
    return PreparedCharComparison(tuple(scores), tuple(sorted(matches)))
