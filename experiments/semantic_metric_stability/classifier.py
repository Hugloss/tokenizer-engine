"""Deterministic regularized baseline; no test-set fitting."""
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from features import signed_similarity


def design_matrix(pairs):
    rows = [signed_similarity(a, b) for a, b in pairs]
    return np.asarray(rows, dtype=float).reshape(-1, 9)


def logistic_pipeline(inverse_strength):
    """Use the same L2 penalty across scikit-learn parameter versions."""
    model = LogisticRegression(solver="lbfgs", max_iter=1000, random_state=0)
    if "alpha" in model.get_params():
        model.set_params(alpha=1.0 / inverse_strength)
    else:
        model.set_params(C=inverse_strength)
    return make_pipeline(StandardScaler(), model)


def fit(pairs, labels, *, regularization=1.0):
    """Fit on TRAIN only; regularization is inverse penalty strength."""
    x = design_matrix(pairs)
    y = np.asarray(labels)
    if y.shape != (len(x),) or set(y.tolist()) != {0, 1}:
        raise ValueError("expected aligned binary labels with both classes")
    if not np.isfinite(regularization) or regularization <= 0:
        raise ValueError("regularization must be finite and positive")
    model = logistic_pipeline(regularization)
    return model.fit(x, y)


def probabilities(model, pairs):
    x = design_matrix(pairs)
    if not len(x):
        return np.empty(0)
    return model.predict_proba(x)[:, 1]
