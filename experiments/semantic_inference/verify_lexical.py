"""Reconstructed independent directional and ordered feature oracles."""
from itertools import combinations, product
from directional_features import directional_features
from order_features import order_features


def text(tokens):
    return " ".join(tokens) or "!"


def verify_directional():
    words = ("bil", "lager", "fordon", "reparerar", "inte", "ä")
    sequences = [s for n in range(7) for s in combinations(words, n)]
    for p, h in product(sequences, repeat=2):
        shared = sum(t in h for t in p)
        union = len(p) + len(h) - shared
        expected = dict(premise_coverage=shared/len(p) if p else 0.0,
                        hypothesis_coverage=shared/len(h) if h else 0.0,
                        jaccard=shared/union if union else 0.0,
                        premise_only=len(p)-shared, hypothesis_only=len(h)-shared)
        actual = directional_features(text(p), text(h))
        if actual != expected:
            raise AssertionError((p,h,expected,actual))
    return len(sequences)**2


def pairs(tokens):
    return list(dict.fromkeys((tokens[i], tokens[i+1]) for i in range(len(tokens)-1)))


def verify_order():
    sequences = [s for n in range(5) for s in product(("bil","lager","fordon"), repeat=n)]
    for p,h in product(sequences, repeat=2):
        a,b = pairs(p),pairs(h)
        shared = sum(t in b for t in a)
        union = len(a)+len(b)-shared
        expected = dict(ordered_equal=int(bool(p) and p==h),
                        premise_bigram_coverage=shared/len(a) if a else 0.0,
                        hypothesis_bigram_coverage=shared/len(b) if b else 0.0,
                        bigram_jaccard=shared/union if union else 0.0)
        actual = order_features(text(p),text(h))
        if actual != expected:
            raise AssertionError((p,h,expected,actual))
    return len(sequences)**2


if __name__ == "__main__":
    print("directional:", verify_directional())
    print("ordered:", verify_order())
