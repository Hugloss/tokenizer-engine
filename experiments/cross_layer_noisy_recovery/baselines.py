"""Deterministic authored-pilot baselines; not EXP055 replay."""
import re
import unicodedata
from fractions import Fraction

def words(text):
    return set(re.findall(r"[^\W_]+", unicodedata.normalize("NFC", text.casefold())))

def trigrams(text):
    return {w[i:i+3] for word in words(text) for w in ["^"+word+"$"]
            for i in range(len(w)-2)}

def predict(text, labels, method):
    if method == "abstain":
        return None
    if method not in ("word", "trigram"):
        raise ValueError("unknown baseline")
    features = words if method == "word" else trigrams
    query = features(text)
    return best_match(query, labels, features)


def best_match(query, labels, features=words):
    """Select a unique positive Jaccard winner with exact rational scores."""
    scores = {}
    for label, description in labels.items():
        target = features(description)
        union = query | target
        scores[label] = Fraction(len(query & target), len(union)) if union else Fraction(0)
    best = max(scores.values(), default=0)
    winners = [label for label, value in scores.items() if value == best]
    return winners[0] if best > 0 and len(winners) == 1 else None
