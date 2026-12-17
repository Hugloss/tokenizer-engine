"""Shared pilot evaluator; model callbacks receive no evaluation annotations."""
from types import MappingProxyType
from .inputs import inference_input
from .metrics import score

def evaluate(rows, labels, predictor):
    rows = tuple(rows)
    ids = [row["id"] for row in rows]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate fixture IDs")
    candidates = MappingProxyType(dict(labels))
    if any(type(k) is not str or not k.strip() or type(v) is not str
           or not v.strip() for k, v in candidates.items()):
        raise ValueError("invalid candidate vocabulary")
    if any(row["label"] is not None and row["label"] not in candidates for row in rows):
        raise ValueError("unknown gold label")
    inputs = tuple(inference_input(row) for row in rows)
    predictions = {}
    for key, source in zip(ids, inputs):
        prediction = predictor(source, candidates)
        if prediction is not None and (type(prediction) is not str
                                       or prediction not in candidates):
            raise ValueError("prediction outside candidate universe")
        predictions[key] = prediction
    return score(rows, predictions), predictions
