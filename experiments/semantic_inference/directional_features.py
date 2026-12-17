"""Literal lexical features, not semantic entailment decisions."""
import re
import unicodedata


def _words(text):
    if type(text) is not str or not text.strip():
        raise ValueError("nonempty text required")
    return set(re.findall(r"[^\W_]+", unicodedata.normalize("NFC", text).casefold()))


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
