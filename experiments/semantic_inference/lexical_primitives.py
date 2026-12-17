"""Experimental lexical primitives; no segmentation or semantic decisions."""
from collections import Counter
import re
import unicodedata


def surface_tokens(text):
    if type(text) is not str or not text.strip():
        raise ValueError("nonempty text required")
    return tuple(re.findall(r"[^\W_]+", unicodedata.normalize("NFC", text).casefold()))


def multiset_coverage(premise, hypothesis):
    p, h = Counter(premise), Counter(hypothesis)
    a, b = sum(p.values()), sum(h.values())
    shared = sum((p & h).values())
    return (shared / a if a else 0.0, shared / b if b else 0.0,
            shared / (a+b-shared) if a+b else 0.0)
