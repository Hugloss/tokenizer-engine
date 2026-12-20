"""Literal lexical features, not semantic entailment decisions."""
from lexical_primitives import surface_tokens


def _words(text):
    return set(surface_tokens(text))


def directional_features(premise, hypothesis):
    p, h = _words(premise), _words(hypothesis)
    shared = len(p & h)
    return {
        "premise_coverage": shared / len(p) if p else 0.0,
        "hypothesis_coverage": shared / len(h) if h else 0.0,
        "jaccard": shared / len(p | h) if p or h else 0.0,
        "premise_only": len(p - h),
        "hypothesis_only": len(h - p),
    }
