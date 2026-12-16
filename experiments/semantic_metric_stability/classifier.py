"""Deterministic regularized baseline; no test-set fitting."""
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from features import signed_similarity


def design_matrix(pairs):
    rows = [signed_similarity(a, b) for a, b in pairs]
    return np.asarray(rows, dtype=float).reshape(-1, 9)


def fit(pairs, labels, *, regularization=1.0):
    """Fit on TRAIN only; regularization is inverse penalty strength."""
    x = design_matrix(pairs)
    y = np.asarray(labels)
    if y.shape != (len(x),) or set(y.tolist()) != {0, 1}:
        raise ValueError("expected aligned binary labels with both classes")
    if not np.isfinite(regularization) or regularization <= 0:
        raise ValueError("regularization must be finite and positive")
    model = make_pipeline(StandardScaler(), LogisticRegression(
        C=regularization, solver="lbfgs", max_iter=1000, random_state=0))
    return model.fit(x, y)


def probabilities(model, pairs):
    x = design_matrix(pairs)
    if not len(x):
        return np.empty(0)
    return model.predict_proba(x)[:, 1]
