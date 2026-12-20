"""Opt-in exclusion diagnostic; does not establish grammatical scope."""
from dataclasses import dataclass
from .baselines import best_match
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
    return best_match(query, labels)
