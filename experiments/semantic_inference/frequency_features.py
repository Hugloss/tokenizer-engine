"""Multiplicity-aware lexical overlap, not semantic equivalence."""
from lexical_primitives import surface_tokens, multiset_coverage


def frequency_features(premise, hypothesis):
    a, b, j = multiset_coverage(surface_tokens(premise), surface_tokens(hypothesis))
    return {"premise_frequency_coverage": a,
            "hypothesis_frequency_coverage": b,
            "frequency_jaccard": j}
