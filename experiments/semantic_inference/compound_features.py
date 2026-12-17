"""Overlap of caller-supplied, context-selected component sequences."""
from collections import Counter


def component_features(premise, hypothesis):
    def counts(tokens):
        if type(tokens) is not tuple or any(type(t) is not str or not t.strip() for t in tokens):
            raise ValueError("tuple of nonempty component strings required")
        return Counter(tokens)
    p, h = counts(premise), counts(hypothesis)
    a, b = sum(p.values()), sum(h.values())
    shared = sum((p & h).values())
    return (shared / a if a else 0.0, shared / b if b else 0.0,
            shared / (a+b-shared) if a+b else 0.0)
