"""Opt-in semantic fusion; preserves the original EXP062 baseline."""
import numpy as np
from fusion import Fusion
from features import signed_similarity

class SemanticFusion(Fusion):
    def __init__(self, relations, vectors, views=("character", "semantic"), *, C=1.0):
        views = tuple(views)
        widths = {"character": 9, "lexical": 6, "semantic": 6}
        if not views or len(set(views)) != len(views) or not set(views) <= widths.keys():
            raise ValueError("invalid evidence views")
        if "semantic" in views and vectors is None:
            raise ValueError("semantic vectors required")
        if "lexical" in views and relations is None:
            raise ValueError("lexical relations required")
        super().__init__(relations, ("character",), C=C)
        self.views = views
        self.vectors = vectors
        self.width = sum(widths[v] for v in views)

    def transform(self, pairs):
        rows = []
        for a, b in pairs:
            row = []
            for view in self.views:
                if view == "character":
                    row.extend(signed_similarity(a, b))
                elif view == "lexical":
                    row.extend(self.relations.signed(a, b))
                else:
                    row.extend(self.vectors.signed(a, b))
            rows.append(row)
        x = np.asarray(rows, dtype=float).reshape(len(rows), self.width)
        if not np.isfinite(x).all():
            raise ValueError("nonfinite evidence")
        return x
