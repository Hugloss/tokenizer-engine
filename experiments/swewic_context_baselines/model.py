"""WSD006: fixed, small, source-neutral Swedish WiC *pair* baselines.

No source acquisition, original publisher text, model weights, training labels,
test labels or private metadata are embedded here. The caller supplies parsed
ReadSplit sources from the reviewed WSD005 gate. This is a pair classifier,
NOT a source-sense ID model or a learned autoregressive tokenizer.
"""
from dataclasses import dataclass
import hashlib
import json
import math
import statistics

from tokenizer_engine.context_features import (
    prepare_mention_context, compare_prepared_contexts,
)
from tokenizer_engine.context_pair import PairOutcome, score_pair_outcomes
from experiments.swewic_evaluation.source_preflight import ReadSplit

FEATURE_COUNT = 9
STEPS = 250
LEARNING_RATE = 0.25
L2 = 0.03
THRESHOLDS = (0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65)


@dataclass(frozen=True)
class PairObservations:
    split: str
    case_ids: tuple[str, ...]
    labels: tuple[bool, ...]
    features: tuple[tuple[float, ...], ...]

    def __post_init__(self):
        if (len(self.case_ids) != len(self.labels) or
                len(self.features) != len(self.labels) or
                any(type(x) is not bool for x in self.labels) or
                len(set(self.case_ids)) != len(self.case_ids) or
                any(len(row) != FEATURE_COUNT or
                    any(type(value) is not float or not math.isfinite(value)
                        for value in row) for row in self.features)):
            raise ValueError("invalid or mismatched context pair observations")

    @property
    def feature_sha256(self) -> str:
        # Only numerical features and counts; do not emit source text or IDs.
        return hashlib.sha256(json.dumps(
            self.features, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


@dataclass(frozen=True)
class FrozenPairModel:
    """Trained on train only; threshold chosen from development only."""
    train_sha256: str
    dev_sha256: str
    means: tuple[float, ...]
    scales: tuple[float, ...]
    weights: tuple[float, ...]
    intercept: float
    dev_threshold: float
    dev_selected_correct: int

    @property
    def model_sha256(self) -> str:
        # Expose an auditable identity, not weights in receipts.
        serial = (self.train_sha256, self.dev_sha256, self.means, self.scales,
                  self.weights, self.intercept, self.dev_threshold)
        return hashlib.sha256(json.dumps(
            serial, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def prepare_pair_observations(split: ReadSplit) -> PairObservations:
    """Prepare every original case once; no global cache or hidden source walks."""
    if type(split) is not ReadSplit:
        raise TypeError("expected preflight-validated original ReadSplit")
    cases = split.cases
    ids, labels, features = [], [], []
    for case in cases:
        a = prepare_mention_context(case.first.document, case.first.mention)
        b = prepare_mention_context(case.second.document, case.second.mention)
        x = compare_prepared_contexts(a, b).vector
        ids.append(case.case_id)
        labels.append(case.gold_same)
        features.append(x)
    return PairObservations(split.name, tuple(ids), tuple(labels),
                            tuple(features))


def _sigmoid(z: float) -> float:
    x = max(-35.0, min(35.0, z))
    return 1.0 / (1.0+math.exp(-x))


def _predict_from(model: FrozenPairModel, row: tuple[float, ...]) -> float:
    if len(row) != FEATURE_COUNT or any(not math.isfinite(x) for x in row):
        raise ValueError("invalid pair feature vector")
    score = model.intercept + sum(
        w * ((value-mean)/scale)
        for value, mean, scale, w in zip(row, model.means, model.scales, model.weights)
    )
    return _sigmoid(score)


def fit_train_and_select_dev(train: PairObservations,
                             dev: PairObservations) -> FrozenPairModel:
    """Fixed 250-step batch logistic, independent DEV-only cutoff search."""
    if not isinstance(train, PairObservations) or not isinstance(dev, PairObservations):
        raise TypeError("expect feature snapshots")
    if train.split != "train" or dev.split != "dev":
        raise ValueError("train-only fit and dev-only cutoff")
    if not train.features or not dev.features:
        raise ValueError("empty train/dev cohort")
    if not any(train.labels) or all(train.labels):
        raise ValueError("train requires both pairwise classes")
    if set(train.case_ids) & set(dev.case_ids):
        raise ValueError("train and dev IDs overlap")
    cols = list(zip(*train.features))
    means = tuple(sum(col)/len(col) for col in cols)
    scales = tuple(max(math.sqrt(sum((x-m)**2 for x in col)/len(col)), 1e-8)
                   for col, m in zip(cols, means))
    whitened = tuple(tuple((x-m)/s for x, m, s in zip(row, means, scales))
                     for row in train.features)
    weights = [0.0]*FEATURE_COUNT
    intercept = 0.0
    size = len(train.features)
    # No shuffling, adaptive early-stop or hyperparameter search.
    for _ in range(STEPS):
        gradient = [0.0]*FEATURE_COUNT
        bias_gradient = 0.0
        for row, y in zip(whitened, train.labels):
            z = intercept + sum(w*x for w, x in zip(weights, row))
            diff = _sigmoid(z) - float(y)
            bias_gradient += diff
            for index in range(FEATURE_COUNT):
                gradient[index] += diff*row[index]
        for index in range(FEATURE_COUNT):
            weights[index] -= LEARNING_RATE * (
                gradient[index]/size + L2*weights[index])
        intercept -= LEARNING_RATE * bias_gradient/size
    if not math.isfinite(intercept) or not all(math.isfinite(x) for x in weights):
        raise ArithmeticError("nonfinite trained numerical coefficients")

    # The *only* model-selection input here is development (not test).
    initial = FrozenPairModel(
        train.feature_sha256, dev.feature_sha256,
        means, scales, tuple(weights), intercept,
        0.5, 0)
    probabilities = tuple(_predict_from(initial, x) for x in dev.features)
    def balanced_accuracy(cut):
        pos = sum(y and p >= cut for y, p in zip(dev.labels, probabilities))
        neg = sum(not y and p < cut for y, p in zip(dev.labels, probabilities))
        npos = sum(dev.labels)
        nneg = len(dev.labels)-npos
        if not npos or not nneg:
            raise ValueError("development must include both classes")
        return (pos/npos+neg/nneg)/2, pos+neg
    chosen = max(
        THRESHOLDS,
        key=lambda cut: (balanced_accuracy(cut)[0], -abs(cut-0.50), -cut))
    correct = balanced_accuracy(chosen)[1]
    return FrozenPairModel(
        train.feature_sha256, dev.feature_sha256,
        means, scales, tuple(weights), intercept,
        chosen, correct)


def predict_pair(model: FrozenPairModel, row: tuple[float, ...]) -> bool:
    """Only score an already-frozen pair feature vector."""
    if not isinstance(model, FrozenPairModel):
        raise TypeError("expected explicit frozen model")
    return _predict_from(model, row) >= model.dev_threshold


def three_baseline_predictions(model: FrozenPairModel,
                               obs: PairObservations) -> dict[str, tuple[bool, ...]]:
    """One feature pass, multiple callers. No recomputation of text features."""
    return {
        "B0_always_same": tuple(True for _ in obs.features),
        "B1_fixed_jaccard": tuple(row[1] >= 0.15 for row in obs.features),
        "B2_train_logistic": tuple(predict_pair(model, row) for row in obs.features),
    }


def evaluate_cohort(obs: PairObservations,
                    predictions: dict[str, tuple[bool, ...]],
                    ids: tuple[str, ...]) -> dict:
    """All prediction variants scored with the same explicit source denominators."""
    lookup = {id_: i for i, id_ in enumerate(obs.case_ids)}
    if not ids or len(ids) != len(set(ids)) or any(id_ not in lookup for id_ in ids):
        raise ValueError("invalid evaluation cohort identities")
    scores = {}
    for model_name, values in predictions.items():
        if len(values) != len(obs.labels):
            raise ValueError("missing source-row predictions")
        score = score_pair_outcomes(
            PairOutcome(id_, obs.labels[lookup[id_]], values[lookup[id_]])
            for id_ in ids)
        scores[model_name] = {
            "total": score.total, "selected": score.selected,
            "abstained": score.abstained,
            "correct": score.correct, "errors": score.errors,
            "coverage": score.coverage,
            "accuracy": score.selected_accuracy,
            "positive_total": score.positive_total,
            "negative_total": score.negative_total,
            "positive_correct": score.positive_correct,
            "negative_correct": score.negative_correct,
            "wilson95": score.selected_accuracy_wilson95,
        }
    return scores
