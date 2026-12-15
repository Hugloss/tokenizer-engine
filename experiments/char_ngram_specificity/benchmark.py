"""Frozen CHARREF002: TRAIN-exclusive n-gram evidence as a selective gate.

No new source, model fitting objective, or synthetic validation threshold sweep.
The frozen public CHARREF001 original remains unchanged and is the comparator.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from math import fsum, sqrt
from types import MappingProxyType
from typing import Mapping
import json

from experiments.char_ngram_reference import benchmark as reference


@dataclass(frozen=True, repr=False)
class SpecificityFit:
    """Private TRAIN-derived lexical evidence; do not log or serialize."""

    char_fit: tuple = field(repr=False)
    exclusive_by_label: Mapping[str, frozenset[str]] = field(repr=False)
    fold_case: bool


def fit(train: tuple[dict, ...], *, fold_case: bool) -> SpecificityFit:
    """Use CHARREF001's already prepared TRAIN exemplars, no second text scan."""
    if type(train) is not tuple or not train or type(fold_case) is not bool:
        raise ValueError("a nonempty native TRAIN tuple and case policy are required")
    frozen_fit = reference._fitted(train, fold_case=fold_case)
    _weights, _unseen, exemplars = frozen_fit
    label_membership: dict[str, set[str]] = defaultdict(set)
    labels = set()
    for label, gram_set, _norm in exemplars:
        if type(label) is not str or not label:
            raise ValueError("valid native training labels are required")
        labels.add(label)
        for gram in gram_set:
            label_membership[gram].add(label)
    if len(labels) < 2:
        raise ValueError("at least two TRAIN classes are required")
    exclusives: dict[str, set[str]] = {label: set() for label in labels}
    for gram, membership in label_membership.items():
        if len(membership) == 1:
            label, = membership
            exclusives[label].add(gram)
    return SpecificityFit(
        frozen_fit,
        MappingProxyType({label: frozenset(grams)
                          for label, grams in sorted(exclusives.items())}),
        fold_case,
    )


def predict_pair(text: str, fitted: SpecificityFit) -> tuple[str | None, str | None]:
    """Return original char prediction and one preregistered gated candidate.

    Reuse exactly one lexical extraction per query for both arms. The reference
    ranking formula is unchanged; regression tests compare original _predict.
    """
    if type(fitted) is not SpecificityFit or type(text) is not str:
        raise ValueError("native fitted TRAIN evidence and text required")
    weights, unseen, exemplars = fitted.char_fit
    grams = reference.character_features(text, fold_case=fitted.fold_case)
    query_norm = fsum(weights.get(g, unseen) for g in sorted(grams))
    if query_norm <= 0:
        return None, None
    maxima: dict[str, float] = {}
    for label, candidate, candidate_norm in exemplars:
        dot = fsum(weights[g] for g in sorted(grams & candidate))
        cosine = dot / sqrt(query_norm * candidate_norm) if candidate_norm else 0.0
        maxima[label] = max(cosine, maxima.get(label, 0.0))
    ranked = sorted(maxima.items(), key=lambda item: (-item[1], item[0]))
    if (not ranked or ranked[0][1] <= 0 or
            (len(ranked) > 1 and ranked[0][1] - ranked[1][1] <= 1e-12)):
        return None, None
    selected = ranked[0][0]
    gated = selected if grams & fitted.exclusive_by_label[selected] else None
    return selected, gated


def _metrics(rows: tuple[dict, ...], predictions: dict[str, str | None]) -> dict:
    if set(predictions) != {row["id"] for row in rows}:
        raise ValueError("predictions must cover every frozen validation case")
    clear = [row for row in rows if row["label"] is not None]
    ambiguous = [row for row in rows if row["label"] is None]
    by_label = sorted({row["label"] for row in clear})
    failures: dict[str, int] = defaultdict(int)
    for row in rows:
        if predictions[row["id"]] != row["label"]:
            failures[row["phenomenon"]] += 1
    return {
        "n": len(rows),
        "correct": sum(predictions[row["id"]] == row["label"] for row in rows),
        "clear_top1": sum(predictions[row["id"]] == row["label"] for row in clear) / len(clear),
        "macro_top1": fsum(
            sum(predictions[row["id"]] == label for row in clear if row["label"] == label) /
            sum(row["label"] == label for row in clear)
            for label in by_label
        ) / len(by_label),
        "clear_coverage": sum(predictions[row["id"]] is not None for row in clear) / len(clear),
        "abstention_accuracy": sum(predictions[row["id"]] is None for row in ambiguous) / len(ambiguous),
        "incorrect_forced_labels": sum(row["label"] is None and predictions[row["id"]] is not None
                                        for row in rows),
        "failures_by_phenomenon": dict(sorted(failures.items())),
    }


def evaluate(train: tuple[dict, ...], validation: tuple[dict, ...]) -> dict:
    """No validation fitting; paired correctness includes every abstention."""
    out = {}
    for domain, fold_case in reference.DOMAIN_CASEFOLD.items():
        source = tuple(row for row in train if row["domain"] == domain)
        held = tuple(row for row in validation if row["domain"] == domain)
        fitted = fit(source, fold_case=fold_case)
        predicted = {row["id"]: predict_pair(row["text"], fitted) for row in held}
        old = {key: pair[0] for key, pair in predicted.items()}
        gated = {key: pair[1] for key, pair in predicted.items()}
        pairs = {"both_correct": 0, "baseline_only": 0, "gate_only": 0, "both_wrong": 0}
        for row in held:
            baseline_correct = old[row["id"]] == row["label"]
            gate_correct = gated[row["id"]] == row["label"]
            key = ("both_correct" if baseline_correct and gate_correct
                   else "baseline_only" if baseline_correct
                   else "gate_only" if gate_correct else "both_wrong")
            pairs[key] += 1
        out[domain] = {
            "train_n": len(source),
            "validation_n": len(held),
            "reference": _metrics(held, old),
            "train_exclusive_gate": _metrics(held, gated),
            "paired": pairs,
        }
    return {
        "status": "retrospective_authored_only",
        "method": "train_label_exclusive_char_ngrams_single_type_gate_v1",
        "domains": out,
    }


if __name__ == "__main__":
    print(json.dumps(evaluate(*reference.load_fixed()), ensure_ascii=False,
                     sort_keys=True, separators=(",", ":")))
