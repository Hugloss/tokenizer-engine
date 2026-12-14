"""Standard-library supervised reliability weights and selective abstention.

This trains on externally supplied labelled evidence, NOT on raw sentences.
Softmax outputs are not calibrated probabilities of semantic correctness.
Do not use the test set for fitting or threshold selection.
"""

from dataclasses import dataclass
import hashlib
import json
import math
from typing import Iterable

from .sense_router import EvidenceSignal


@dataclass(frozen=True)
class LabeledSignals:
    case_id: str
    split: str  # train, validation, test, shift
    gold: str | None  # None means true context is ambiguous/unresolved
    signals: tuple[EvidenceSignal, ...]


@dataclass(frozen=True)
class Prediction:
    chosen: str
    scores: tuple[tuple[str, float], ...]
    active_families: tuple[str, ...]
    unknown_families: tuple[str, ...]

    @property
    def confidence(self) -> float:
        return max(score for _, score in self.scores)


@dataclass(frozen=True)
class Selection:
    choice: str | None
    reason: str
    prediction: Prediction


@dataclass(frozen=True)
class GatePolicy:
    threshold: float
    min_families: int = 2
    abstain_all: bool = False
    validation_selected: int = 0
    validation_unsafe: int = 0


@dataclass(frozen=True)
class FamilyModel:
    senses: tuple[str, ...]
    families: tuple[str, ...]
    weights: tuple[float, ...]
    biases: tuple[float, ...]
    training_sha256: str
    fitting_steps: int

    def predict(self, signals: Iterable[EvidenceSignal]) -> Prediction:
        values, active, unknown = _features(tuple(signals), self.senses, self.families)
        logits = [self.biases[k] + sum(w * values[f][k]
                    for f, w in enumerate(self.weights))
                  for k in range(len(self.senses))]
        maximum = max(logits)
        relative = [math.exp(z - maximum) for z in logits]
        denominator = sum(relative)
        return Prediction(self.senses[max(range(len(logits)), key=lambda k: (logits[k], -k))],
                          tuple((s, value / denominator) for s, value in zip(self.senses, relative)),
                          active, unknown)

    def select(self, signals: Iterable[EvidenceSignal], policy: GatePolicy) -> Selection:
        if not isinstance(policy, GatePolicy) or type(policy.min_families) is not int or policy.min_families < 1:
            raise ValueError("invalid selection policy")
        if (type(policy.threshold) not in (int, float) or not math.isfinite(policy.threshold) or
                policy.threshold < 0.5 or policy.threshold > 1.1 or type(policy.abstain_all) is not bool):
            raise ValueError("invalid threshold policy")
        pred = self.predict(signals)
        if policy.abstain_all:
            return Selection(None, "validation_risk_budget", pred)
        if len(pred.active_families) < policy.min_families:
            return Selection(None, "insufficient_families", pred)
        if pred.confidence < policy.threshold:
            return Selection(None, "low_model_support", pred)
        return Selection(pred.chosen, "selected", pred)


def _validate_rows(rows: tuple[LabeledSignals, ...], split: str,
                   senses: tuple[str, ...]) -> None:
    if not rows:
        raise ValueError("empty cohort")
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, LabeledSignals) or row.split != split or not row.case_id:
            raise ValueError("wrong split or malformed row")
        if row.case_id in seen:
            raise ValueError("duplicate case_id")
        seen.add(row.case_id)
        if row.gold is not None and row.gold not in senses:
            raise ValueError("unknown gold label")
        if not isinstance(row.signals, tuple):
            raise TypeError("signals must be a tuple")
        for signal in row.signals:
            if not isinstance(signal, EvidenceSignal) or signal.sense_id not in senses:
                raise ValueError("unknown or malformed evidence")
            if (not signal.family or type(signal.family) is not str or
                    not signal.provider or type(signal.provider) is not str or
                    type(signal.strength) not in (int, float) or
                    not math.isfinite(signal.strength) or signal.strength < 0):
                raise ValueError("invalid source family/strength")


def _features(signals: tuple[EvidenceSignal, ...], senses: tuple[str, ...],
              families: tuple[str, ...]) -> tuple[tuple[tuple[float, ...], ...], tuple[str, ...], tuple[str, ...]]:
    keys = set(senses)
    family_index = {name: index for index, name in enumerate(families)}
    sense_index = {name: index for index, name in enumerate(senses)}
    weights = [[0.0] * len(senses) for _ in families]
    active = set()
    unknown = set()
    for signal in signals:
        if not isinstance(signal, EvidenceSignal) or signal.sense_id not in keys:
            raise ValueError("unknown signal sense")
        if (type(signal.family) is not str or not signal.family or
                type(signal.provider) is not str or not signal.provider or
                type(signal.strength) not in (int, float) or
                not math.isfinite(signal.strength) or signal.strength < 0):
            raise ValueError("invalid signal")
        if signal.family not in family_index:
            unknown.add(signal.family)
            continue
        index = family_index[signal.family]
        value = min(float(signal.strength), 3.0) / 3.0
        weights[index][sense_index[signal.sense_id]] = max(weights[index][sense_index[signal.sense_id]], value)
        if value > 0:
            active.add(signal.family)
    return (tuple(tuple(row) for row in weights), tuple(sorted(active)), tuple(sorted(unknown)))


def _manifest(rows: tuple[LabeledSignals, ...]) -> str:
    # Textual IDs and numeric scores only; no source documents or private data.
    data = [(r.case_id, r.split, r.gold,
             [(s.sense_id, s.provider, s.family, s.strength) for s in r.signals]) for r in rows]
    return hashlib.sha256(json.dumps(data, ensure_ascii=False,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def fit_family_model(rows: Iterable[LabeledSignals], senses: tuple[str, ...], *,
                     steps: int = 300, learning_rate: float = 0.5,
                     l2: float = 0.1) -> FamilyModel:
    """Fixed-step deterministic regularized softmax; train rows ONLY."""
    training = tuple(rows)
    if (not isinstance(senses, tuple) or len(senses) < 2 or
            len(set(senses)) != len(senses) or any(type(s) is not str or not s for s in senses)):
        raise ValueError("invalid sense IDs")
    if (type(steps) is not int or steps < 1 or steps > 10000 or
            type(learning_rate) not in (int, float) or not 0 < learning_rate <= 1 or
            type(l2) not in (int, float) or not 0 <= l2 <= 10):
        raise ValueError("invalid fixed training configuration")
    _validate_rows(training, "train", senses)
    labeled = [r for r in training if r.gold is not None]
    if not labeled or any(not any(r.gold == s for r in labeled) for s in senses):
        raise ValueError("missing training labels for at least one sense")
    families = tuple(sorted({signal.family for row in training for signal in row.signals}))
    if not families:
        raise ValueError("no training evidence families")
    xs = [_features(row.signals, senses, families)[0] for row in labeled]
    labels = [senses.index(row.gold) for row in labeled]
    n, m, k = len(labeled), len(families), len(senses)
    weights, biases = [0.0] * m, [0.0] * k
    for _ in range(steps):
        weight_grad = [l2 * w for w in weights]
        bias_grad = [l2 * b for b in biases]
        for data, truth in zip(xs, labels):
            logits = [biases[c] + sum(weights[f] * data[f][c] for f in range(m)) for c in range(k)]
            z = max(logits)
            exps = [math.exp(value - z) for value in logits]
            total = sum(exps)
            # Reuse the already computed exponentials; do not call exp twice.
            diff = [exps[c] / total - (c == truth) for c in range(k)]
            for c in range(k):
                bias_grad[c] += diff[c] / n
            for f in range(m):
                weight_grad[f] += sum(diff[c] * data[f][c] for c in range(k)) / n
        weights = [w - learning_rate * dw for w, dw in zip(weights, weight_grad)]
        biases = [b - learning_rate * db for b, db in zip(biases, bias_grad)]
    return FamilyModel(senses, families, tuple(weights), tuple(biases),
                       _manifest(training), steps)


def equal_family_reference(senses: tuple[str, ...], families: tuple[str, ...]) -> FamilyModel:
    if len(set(senses)) != len(senses) or len(senses) < 2 or not families:
        raise ValueError("invalid fixed baseline")
    return FamilyModel(senses, families, tuple(1.0 for _ in families),
                       tuple(0.0 for _ in senses), "baseline:no_fit", 0)


def tune_validation(model: FamilyModel, rows: Iterable[LabeledSignals], *,
                    max_unsafe_rate: float = 0.15, min_selected: int = 10,
                    min_families: int = 2) -> GatePolicy:
    """Choose from frozen grid with validation only; fail closed if infeasible.

    Observed validation error rate is NOT a statistical population guarantee.
    """
    validation = tuple(rows)
    _validate_rows(validation, "validation", model.senses)
    if (type(min_selected) is not int or min_selected < 1 or
            type(min_families) is not int or min_families < 1 or
            type(max_unsafe_rate) not in (int, float) or not 0 <= max_unsafe_rate <= 1):
        raise ValueError("invalid validation budget")
    predictions = [(r, model.predict(r.signals)) for r in validation]
    best = None
    for threshold in tuple(0.5 + 0.05 * i for i in range(10)) + (0.99,):
        selected = [(r, p) for r, p in predictions
                    if len(p.active_families) >= min_families and p.confidence >= threshold]
        n = len(selected)
        unsafe = sum(r.gold is None or r.gold != p.chosen for r, p in selected)
        if n < min_selected or unsafe / n > max_unsafe_rate:
            continue
        # Maximize coverage; among ties prefer lower observed error and higher threshold.
        candidate = (n, -unsafe, threshold)
        if best is None or candidate > best[0]:
            best = (candidate, n, unsafe, threshold)
    if best is None:
        return GatePolicy(1.1, min_families, True, 0, 0)
    return GatePolicy(best[3], min_families, False, best[1], best[2])
