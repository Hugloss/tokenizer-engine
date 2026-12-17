"""Multiplicity-aware lexical overlap, not semantic equivalence."""
from collections import Counter
import re
import unicodedata


def frequency_features(premise, hypothesis):
    def counts(text):
        if type(text) is not str or not text.strip():
            raise ValueError("nonempty text required")
        return Counter(re.findall(r"[^\W_]+", unicodedata.normalize("NFC", text).casefold()))
    p, h = counts(premise), counts(hypothesis)
    a, b = sum(p.values()), sum(h.values())
    shared = sum((p & h).values())
    return {"premise_frequency_coverage": shared / a if a else 0.0,
            "hypothesis_frequency_coverage": shared / b if b else 0.0,
            "frequency_jaccard": shared / (a+b-shared) if a+b else 0.0}
