"""Opt-in exclusion diagnostic; does not establish grammatical scope."""
from dataclasses import dataclass
from fractions import Fraction
from .baselines import words
from .compound_matching import features
from .inputs import InferenceInput
from .polarity import scoped_tokens

@dataclass(frozen=True)
class PolarFeatures:
    positive: frozenset[str]
    excluded: frozenset[str]

def polar_features(source, splitter, *, head_forms=None):
    positive = set()
    excluded = set()
    cache = {}
    for token in scoped_tokens(source.text):
        target = excluded if token.excluded else positive
        if token.surface not in cache:
            cache[token.surface] = features(InferenceInput(token.surface), splitter,
                                            head_forms=head_forms, mode="inflected_heads")
        target.update(cache[token.surface])
    return PolarFeatures(frozenset(positive), frozenset(excluded))

def predict_polar(source, labels, splitter, *, head_forms=None, ignore_polarity=False):
    evidence = polar_features(source, splitter, head_forms=head_forms)
    # Conflicting terms are not positive support. Exclusion is not a class veto.
    query = (evidence.positive | evidence.excluded if ignore_polarity
             else evidence.positive - evidence.excluded)
    scores = {}
    for label, description in labels.items():
        target = words(description)
        union = query | target
        scores[label] = Fraction(len(query & target), len(union)) if union else Fraction(0)
    best = max(scores.values(), default=0)
    winners = [label for label, value in scores.items() if value == best]
    return winners[0] if best > 0 and len(winners) == 1 else None
