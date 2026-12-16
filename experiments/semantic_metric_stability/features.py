"""Symmetric lexical evidence primitives for EXP062 (not a fitted model)."""
import unicodedata
from collections import Counter
import numpy as np


def normalize(word):
    return unicodedata.normalize('NFC', word.casefold())


def grams(word, n):
    if n < 1:
        raise ValueError('n must be positive')
    word = '\x02' + normalize(word) + '\x03'
    return Counter(word[i:i+n] for i in range(len(word)-n+1))


def cosine(a, b):
    denom = (sum(v*v for v in a.values()) * sum(v*v for v in b.values())) ** .5
    return sum(v*b.get(k, 0) for k,v in a.items()) / denom if denom else 0.0


def symmetric_pair(a, b):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if a.ndim != 1 or a.shape != b.shape or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError('expected matching finite vectors')
    return np.concatenate((np.abs(a-b), a*b))


def signed_similarity(left, right):
    """Ordered (support, exclude) cues; pair reversal is symmetric."""
    if len(left) != 2 or len(right) != 2:
        raise ValueError('expected two roles per mention')
    result = []
    for n in (1, 2, 3):
        p, q = (grams(w,n) for w in left)
        r, s = (grams(w,n) for w in right)
        result.extend((cosine(p,r), cosine(q,s), (cosine(p,s)+cosine(q,r))/2))
    return np.asarray(result)
