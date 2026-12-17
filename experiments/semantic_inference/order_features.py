"""Ordered lexical features, not grammatical-role or entailment predictions."""
import re
import unicodedata


def _tokens(text):
    if type(text) is not str or not text.strip():
        raise ValueError("nonempty text required")
    return tuple(re.findall(r"[^\W_]+", unicodedata.normalize("NFC", text).casefold()))


def order_features(premise, hypothesis):
    p, h = _tokens(premise), _tokens(hypothesis)
    pb, hb = set(zip(p, p[1:])), set(zip(h, h[1:]))
    shared = len(pb & hb)
    return {
        "ordered_equal": int(bool(p) and p == h),
        "premise_bigram_coverage": shared / len(pb) if pb else 0.0,
        "hypothesis_bigram_coverage": shared / len(hb) if hb else 0.0,
        "bigram_jaccard": shared / len(pb | hb) if pb or hb else 0.0,
    }
