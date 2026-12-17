"""Fixed coverage interpolation, not learned reliability or calibrated confidence."""
import numpy as np
from coverage_fusion import CoverageFusion

class SoftCoverageFusion(CoverageFusion):
    def weight(self, pair):
        a,b = pair
        evidence = self.relations.signed(a,b)
        return (evidence[1]+evidence[3]+2*evidence[5])/4

    def probabilities(self, pairs):
        if self.models is None:
            raise ValueError("fit before prediction")
        pairs = list(pairs)
        fallback, combined = self.models
        result = fallback.probabilities(pairs)
        weights = np.asarray([self.weight(pair) for pair in pairs], dtype=float)
        indices = np.flatnonzero(weights > 0)
        if len(indices):
            p = combined.probabilities([pairs[i] for i in indices])
            w = weights[indices]
            result[indices] = (1-w)*result[indices]+w*p
        return result
