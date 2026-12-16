"""Regularized learned fusion of independent evidence views."""
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from features import signed_similarity

class Fusion:
    def __init__(self, relations, views=("character", "lexical"), *, C=1.0):
        self.views = tuple(views)
        if not self.views or len(set(self.views)) != len(self.views) or not set(self.views) <= {"character", "lexical"}:
            raise ValueError("invalid evidence views")
        if not np.isfinite(C) or C <= 0:
            raise ValueError("invalid regularization")
        self.relations = relations
        self.C = C
        self.model = None

    def transform(self, pairs):
        width = sum({"character":9,"lexical":6}[v] for v in self.views)
        rows = []
        for a,b in pairs:
            row = []
            for view in self.views:
                row.extend(signed_similarity(a,b) if view == "character" else self.relations.signed(a,b))
            rows.append(row)
        return np.asarray(rows,dtype=float).reshape(-1,width)

    def fit(self, pairs, labels):
        x = self.transform(pairs)
        y = np.asarray(labels)
        if y.shape != (len(x),) or set(y.tolist()) != {0,1}:
            raise ValueError("expected aligned binary labels")
        model = make_pipeline(StandardScaler(), LogisticRegression(C=self.C,solver="lbfgs",max_iter=1000,random_state=0))
        self.model = model.fit(x,y)
        return self

    def probabilities(self,pairs):
        if self.model is None:
            raise ValueError("fit before prediction")
        x = self.transform(pairs)
        return self.model.predict_proba(x)[:,1] if len(x) else np.empty(0)
