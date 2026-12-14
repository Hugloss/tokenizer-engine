"""Frozen WSD006 Swedish Word-in-Context standard-library baselines.

No source metadata, gold label, held-out test text or test annotation is used
for fitting IDF/vocabulary, coefficients, confidence or thresholds. No claims
about individual SALDO/Wiktionary sense IDs or approved paraphrases.
"""

from collections import Counter, deque
from dataclasses import dataclass
import hashlib
import json
import math
from types import MappingProxyType
from typing import Iterable, Mapping

from experiments.swewic_evaluation.source_preflight import Focus, ReadSplit, WiCPair


N_WINDOW = 6
N_EPOCHS = 250
LEARNING_RATE = 0.8
L2 = 0.01
FEATURE_NAMES = ("same_surface", "window_cosine", "unigram_jaccard",
                 "same_prev_word", "same_next_word",
                 "window_left_overlap", "window_right_overlap")


@dataclass(frozen=True, slots=True)
class PreparedContext:
    left: tuple[str, ...]
    right: tuple[str, ...]
    combined: tuple[str, ...]
    text_sha256: str
    mention_start: int
    mention_end: int


@dataclass(frozen=True, slots=True)
class LearnedPairModel:
    weights: tuple[float, ...]
    train_source_sha256: str
    feature_inventory_sha256: str
    epochs: int = N_EPOCHS
    learning_rate: float = LEARNING_RATE
    l2: float = L2

    def predict_proba(self, features: tuple[float, ...]) -> float:
        if len(features) != len(FEATURE_NAMES):
            raise ValueError("fixed feature width changed")
        z = self.weights[0] + sum(w*x for w, x in zip(self.weights[1:], features))
        z = max(-40.0, min(40.0, z))
        return 1.0/(1.0 + math.exp(-z))


class ContextFeatureCompiler:
    """Train-only inverse document frequencies and reusable context evidence.

    The cache exposes read-only *current* derived context records (not hidden
    source-file rescans), and the learned vocabulary is built ONLY from train.
    Consumers can reuse a fitted compiler across train/dev/test inference.
    """

    def __init__(self, train: ReadSplit):
        if not isinstance(train, ReadSplit) or train.name != "train":
            raise ValueError("IDF must be trained on the original train split")
        self.train_source_sha256 = train.source_sha256
        self._prepared: dict[tuple[str, int, int], PreparedContext] = {}
        docfreq: Counter[str] = Counter()
        for pair in train.cases:
            for focus in (pair.first, pair.second):
                record = self.context_features(focus)
                docfreq.update(set(record.combined))
        self.training_occurrences = 2*len(train.cases)
        self.idf: Mapping[str, float] = MappingProxyType({
            token: math.log((1+self.training_occurrences)/(1+count))+1
            for token, count in sorted(docfreq.items())
        })
        declaration = json.dumps([
            self.train_source_sha256, N_WINDOW, FEATURE_NAMES,
            sorted(docfreq.items())
        ], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self.feature_inventory_sha256 = hashlib.sha256(declaration).hexdigest()

    @property
    def prepared_contexts(self) -> Mapping[tuple[str, int, int], PreparedContext]:
        return MappingProxyType(self._prepared)

    def context_features(self, focus: Focus) -> PreparedContext:
        if not isinstance(focus, Focus):
            raise TypeError("expected exact source-aligned focus occurrence")
        key = (focus.document.sha256, focus.mention.start, focus.mention.end)
        known = self._prepared.get(key)
        if known is not None:
            return known
        # Single bounded pass through original compiled words. Repeated
        # sentence-window queries reuse this indexed prepared record.
        before = deque(maxlen=N_WINDOW)
        after = []
        for word in focus.document.words:
            if word.end <= focus.mention.start:
                before.append(word.surface.casefold())
            elif word.start >= focus.mention.end:
                after.append(word.surface.casefold())
                if len(after) == N_WINDOW:
                    break
        left = tuple(before)
        right = tuple(after)
        prepared = PreparedContext(left, right, left+right, key[0], key[1], key[2])
        self._prepared[key] = prepared
        return prepared

    def _cosine(self, a: tuple[str, ...], b: tuple[str, ...]) -> float:
        ca, cb = Counter(a), Counter(b)
        if not ca or not cb:
            return 0.0
        default_idf = math.log(1+self.training_occurrences) + 1
        def weight(term, count):
            return count * self.idf.get(term, default_idf)
        w1 = {t: weight(t, n) for t, n in ca.items()}
        w2 = {t: weight(t, n) for t, n in cb.items()}
        dot = sum(w1[t]*w2[t] for t in sorted(ca.keys() & cb.keys()))
        n1 = math.sqrt(sum(w*w for w in w1.values()))
        n2 = math.sqrt(sum(w*w for w in w2.values()))
        return max(0.0, min(1.0, dot/(n1*n2))) if n1 and n2 else 0.0

    @staticmethod
    def _jaccard(a: tuple[str, ...], b: tuple[str, ...]) -> float:
        x, y = set(a), set(b)
        return len(x & y)/len(x | y) if x or y else 0.0

    def pair_features(self, pair: WiCPair) -> tuple[float, ...]:
        if not isinstance(pair, WiCPair):
            raise TypeError("expected publisher-aligned pair")
        a, b = self.context_features(pair.first), self.context_features(pair.second)
        return (
            float(pair.first.mention.surface.casefold() ==
                  pair.second.mention.surface.casefold()),
            self._cosine(a.combined, b.combined),
            self._jaccard(a.combined, b.combined),
            float(bool(a.left and b.left and a.left[-1] == b.left[-1])),
            float(bool(a.right and b.right and a.right[0] == b.right[0])),
            self._jaccard(a.left, b.left),
            self._jaccard(a.right, b.right),
        )


def fit_logistic(train: ReadSplit, compiler: ContextFeatureCompiler) -> LearnedPairModel:
    if train.name != "train" or compiler.train_source_sha256 != train.source_sha256:
        raise ValueError("refusing nontraining data for coefficient fitting")
    features = tuple(compiler.pair_features(pair) for pair in train.cases)
    y = tuple(float(pair.gold_same) for pair in train.cases)
    weights = [0.0]*(len(FEATURE_NAMES)+1)
    n = len(y)
    if n < 2:
        raise ValueError("not enough training cases")
    for _ in range(N_EPOCHS):
        grad = [0.0]*len(weights)
        for x, target in zip(features, y):
            z = max(-40.0, min(40.0, weights[0] +
                             sum(w*f for w, f in zip(weights[1:], x))))
            error = 1.0/(1.0 + math.exp(-z)) - target
            grad[0] += error
            for i, f in enumerate(x, 1):
                grad[i] += error*f
        weights[0] -= LEARNING_RATE * grad[0]/n
        for i in range(1, len(weights)):
            weights[i] -= LEARNING_RATE*(grad[i]/n+L2*weights[i])
    return LearnedPairModel(tuple(weights), train.source_sha256,
                            compiler.feature_inventory_sha256)


def choose_threshold(dev: ReadSplit, values: tuple[float, ...], *,
                     grid: tuple[float, ...]) -> tuple[float, float]:
    """Validation-only balanced/development score selection, no heldout labels."""
    if dev.name != "dev" or len(values) != len(dev.cases):
        raise ValueError("threshold input must be entire development cohort")
    if len(set(grid)) != len(grid):
        raise ValueError("nonunique threshold grid")
    scored = []
    for threshold in grid:
        if not 0 <= threshold <= 1:
            raise ValueError("invalid candidate threshold")
        right = sum((value >= threshold) == case.gold_same
                    for value, case in zip(values, dev.cases))
        scored.append((right/len(dev.cases), -abs(threshold-.5), threshold, right))
    best = max(scored)
    return best[2], best[0]


def choose_selective_margin(dev: ReadSplit, probabilities: tuple[float, ...],
                            cutoff: float) -> tuple[float | None, int, int]:
    """Dev-only 15% empirical error target, with >=30 decisions required.

    If no safe enough dev coverage exists, explicitly return None to
    represent abstain-all. This is NOT a statistical population guarantee.
    """
    if dev.name != "dev" or len(probabilities) != len(dev.cases):
        raise ValueError("selection must use original complete development data")
    for m in (i*0.05 for i in range(10)):
        chosen = [(p >= cutoff, case.gold_same)
                  for p, case in zip(probabilities, dev.cases)
                  if abs(p-0.5)+1e-12 >= m]
        wrong = sum(pred != gold for pred, gold in chosen)
        if len(chosen) >= 30 and wrong/len(chosen) <= 0.15:
            return m, len(chosen), wrong
    return None, 0, 0
