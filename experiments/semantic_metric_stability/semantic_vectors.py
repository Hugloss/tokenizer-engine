"""Experimental exact-lookup vector evidence; no resource or model bundled."""
import numpy as np
from features import normalize

class SemanticVectors:
    def __init__(self, vectors):
        self._vectors = {}
        width = None
        for word, value in vectors.items():
            key = normalize(word)
            v = np.asarray(value, dtype=float)
            if not key or key in self._vectors or v.ndim != 1 or not v.size or not np.isfinite(v).all():
                raise ValueError("invalid or duplicate vector")
            if width is not None and v.size != width:
                raise ValueError("inconsistent vector width")
            width = v.size
            scale = np.max(np.abs(v))
            if scale == 0:
                raise ValueError("zero vector")
            v = v / scale
            self._vectors[key] = v / np.linalg.norm(v)

    def compare(self, a, b):
        x, y = self._vectors.get(normalize(a)), self._vectors.get(normalize(b))
        if x is None or y is None:
            return 0., 0.
        return float(np.clip(np.dot(x, y), -1., 1.)), 1.

    def signed(self, left, right):
        p, n = left
        q, m = right
        a, b = self.compare(p, m), self.compare(n, q)
        return (*self.compare(p, q), *self.compare(n, m),
                *((x+y)/2 for x,y in zip(a,b)))
