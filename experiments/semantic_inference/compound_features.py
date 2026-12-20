"""Overlap of caller-supplied, context-selected component sequences."""
from lexical_primitives import multiset_coverage


def component_features(premise, hypothesis):
    for tokens in (premise, hypothesis):
        if type(tokens) is not tuple or any(type(t) is not str or not t.strip() for t in tokens):
            raise ValueError("tuple of nonempty component strings required")
    return multiset_coverage(premise, hypothesis)
