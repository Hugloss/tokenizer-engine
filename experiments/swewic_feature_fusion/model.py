"""WSD016 train-only eight-feature word+character context logistic.

Experimental, not a trained default tokenizer. Reuses original WSD006's
seven source-neutral pair features and WSD014's *separately prepared*
character 3/4/5-gram IDF cosine. Publisher DEV/TEST labels never enter
the model fit or any feature representation.
"""
from dataclasses import dataclass
import hashlib
import json
import math

from experiments.swewic_evaluation.source_preflight import ReadSplit, WiCPair
from experiments.swewic_prediction.baselines import (
    ContextFeatureCompiler, FEATURE_NAMES,
    N_EPOCHS, LEARNING_RATE, L2,
)
from experiments.swewic_char_context.model import CharContextCompiler


FEATURE_ORDER = FEATURE_NAMES + ("train_only_char_idf_cosine",)


@dataclass(frozen=True, slots=True)
class TrainOnlyContextFusion:
    """Immutable fitted coefficients with explicit training-source provenance."""

    weights: tuple[float, ...]
    train_source_sha256: str
    word_feature_sha256: str
    char_feature_sha256: str
    fit_sha256: str

    def predict_proba(self, features: tuple[float, ...]) -> float:
        if (type(features) is not tuple
                or len(features) != len(FEATURE_ORDER)
                or any(type(v) not in (int, float)
                       or not math.isfinite(v) or not 0 <= v <= 1
                       for v in features)):
            raise ValueError("invalid bounded eight-feature context vector")
        z = self.weights[0] + sum(
            w * x for w, x in zip(self.weights[1:], features, strict=True))
        z = max(-40.0, min(40.0, z))
        return 1.0 / (1.0 + math.exp(-z))


def pair_features(
    case: WiCPair, word: ContextFeatureCompiler,
    char: CharContextCompiler,
) -> tuple[float, ...]:
    """Original source-aligned mention evidence; no original gold label."""
    if (not isinstance(case, WiCPair)
            or not isinstance(word, ContextFeatureCompiler)
            or not isinstance(char, CharContextCompiler)
            or char.word_compiler is not word
            or char.train_source_sha256 != word.train_source_sha256):
        raise ValueError("fused pair features require matching train compilers")
    seven = word.pair_features(case)
    extra = char.score_pair(case)
    values = seven + (extra,)
    if (len(values) != len(FEATURE_ORDER)
            or any(not math.isfinite(x) or not 0 <= x <= 1 for x in values)):
        raise ValueError("nonfinite original context features")
    return values


def fit_train_only(
    train: ReadSplit, word: ContextFeatureCompiler,
    char: CharContextCompiler,
) -> TrainOnlyContextFusion:
    """Single deterministic original TRAIN full-batch fit; never cross split."""
    if (not isinstance(train, ReadSplit) or train.name != "train"
            or not 2 <= train.size <= 100_000
            or not isinstance(word, ContextFeatureCompiler)
            or not isinstance(char, CharContextCompiler)
            or word.train_source_sha256 != train.source_sha256
            or char.train_source_sha256 != train.source_sha256
            or char.word_compiler is not word):
        raise ValueError("WSD016 training must use one matching TRAIN source")
    observations = tuple(pair_features(case, word, char) for case in train.cases)
    labels = tuple(float(case.gold_same) for case in train.cases)
    if len(observations) != len(labels):
        raise AssertionError("train-only source/label count mismatch")
    weights = [0.0] * (len(FEATURE_ORDER) + 1)
    n = len(labels)
    for _ in range(N_EPOCHS):
        gradients = [0.0] * len(weights)
        for vector, target in zip(observations, labels, strict=True):
            z = max(-40.0, min(40.0, weights[0] + sum(
                w * v for w, v in zip(weights[1:], vector, strict=True))))
            error = (1.0 / (1.0 + math.exp(-z))) - target
            gradients[0] += error
            for i, v in enumerate(vector, 1):
                gradients[i] += error * v
        weights[0] -= LEARNING_RATE * gradients[0] / n
        for i in range(1, len(weights)):
            weights[i] -= LEARNING_RATE * (
                gradients[i] / n + L2 * weights[i])
    declaration = json.dumps([
        train.source_sha256,
        word.feature_inventory_sha256,
        char.feature_inventory_sha256,
        FEATURE_ORDER, N_EPOCHS, LEARNING_RATE, L2, weights,
    ], ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False).encode("utf-8")
    return TrainOnlyContextFusion(
        weights=tuple(weights),
        train_source_sha256=train.source_sha256,
        word_feature_sha256=word.feature_inventory_sha256,
        char_feature_sha256=char.feature_inventory_sha256,
        fit_sha256=hashlib.sha256(declaration).hexdigest(),
    )
