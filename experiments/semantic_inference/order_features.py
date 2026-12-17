"""Ordered lexical features, not grammatical-role or entailment predictions."""
from lexical_primitives import surface_tokens


def order_features(premise, hypothesis):
    p, h = surface_tokens(premise), surface_tokens(hypothesis)
    pb, hb = set(zip(p, p[1:])), set(zip(h, h[1:]))
    shared = len(pb & hb)
    return {
        "ordered_equal": int(bool(p) and p == h),
        "premise_bigram_coverage": shared / len(pb) if pb else 0.0,
        "hypothesis_bigram_coverage": shared / len(hb) if hb else 0.0,
        "bigram_jaccard": shared / len(pb | hb) if pb or hb else 0.0,
    }
