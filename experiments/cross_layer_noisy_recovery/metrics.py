"""Pilot-only metrics. No fitting or linguistic inference."""
from dataclasses import dataclass
from typing import Mapping

@dataclass(frozen=True)
class Metrics:
    total: int
    answerable: int
    correct_answerable: int
    unknown: int
    correct_abstention: int
    covered: int
    wrong_covered: int

    @property
    def selective_risk(self):
        return self.wrong_covered / self.covered if self.covered else None

def score(rows, predictions: Mapping[str, str | None]) -> Metrics:
    """Require one explicit prediction per unique row; None means abstention."""
    rows = tuple(rows)
    ids = [row["id"] for row in rows]
    if len(set(ids)) != len(ids) or set(ids) != set(predictions):
        raise ValueError("prediction IDs must exactly match unique fixture IDs")
    a = ca = u = cu = c = w = 0
    for row in rows:
        gold = row["label"]
        pred = predictions[row["id"]]
        if pred is not None and (type(pred) is not str or not pred.strip()):
            raise ValueError("prediction must be a nonempty label or None")
        if gold is None:
            u += 1
            cu += pred is None
        else:
            a += 1
            ca += pred == gold
        if pred is not None:
            c += 1
            w += pred != gold
    return Metrics(len(rows), a, ca, u, cu, c, w)
