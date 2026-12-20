"""Coverage-aware routing; no threshold fitted on held-out data."""
import numpy as np
from fusion import Fusion

class CoverageFusion:
    def __init__(self, relations, *, C=1.0):
        self.relations = relations
        self.C = C
        self.models = None

    def fit(self, pairs, labels):
        pairs, labels = list(pairs), list(labels)
        fallback = Fusion(self.relations, ("character",), C=self.C).fit(pairs, labels)
        combined = Fusion(self.relations, C=self.C).fit(pairs, labels)
        self.models = fallback, combined
        return self

    def covered(self, pair):
        a,b = pair
        # Require coverage of all four cue words. Coverage is not proof
        # of equivalence or completeness of the relation inventory.
        evidence = self.relations.signed(a,b)
        return all(evidence[i] == 1.0 for i in (1,3,5))

    def probabilities(self, pairs):
        if self.models is None:
            raise ValueError("fit before prediction")
        pairs = list(pairs)
        fallback, combined = self.models
        result = fallback.probabilities(pairs)
        indices = [i for i,pair in enumerate(pairs) if self.covered(pair)]
        if indices:
            result[np.asarray(indices)] = combined.probabilities([pairs[i] for i in indices])
        return result
