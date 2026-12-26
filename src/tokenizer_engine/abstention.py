"""Abstention calibration (D8): coverage/accuracy machinery.

Given scored decisions (score, correct) from a validation cohort,
sweep abstention thresholds and report coverage vs covered accuracy.
Callers must supply validation rows and declare the split when known.
The helper rejects non-validation splits but cannot verify their origin.
Scores of one labelled kind are compared as ranks, never interpreted as
probabilities. Real calibration needs untouched data per D5 audit.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .contract import Score, _score_value

ScoredRows = Iterable[tuple[Score | float, bool]]


def _value(score: Score | float) -> float:
    if isinstance(score, Score):
        return score.value
    return _score_value(score)


@dataclass(frozen=True)
class CurvePoint:
    threshold: float
    coverage: float        # fraction not abstained
    covered_accuracy: float | None  # None when coverage is 0
    covered: int
    total: int
    score_kind: str | None = None


def coverage_curve(scored: ScoredRows) -> tuple[CurvePoint, ...]:
    rows = []
    kinds = set()
    for score, correct in scored:
        if type(correct) is not bool:
            raise ValueError("correct must be boolean")
        kinds.add(score.kind if isinstance(score, Score) else None)
        if len(kinds) > 1:
            raise ValueError("scores must share one score kind")
        rows.append((_value(score), correct))
    rows.sort(reverse=True)
    if not rows:
        raise ValueError("empty scored cohort")
    kind = kinds.pop()
    points = []
    covered = correct = 0
    index = 0
    thresholds = sorted({score for score, _ in rows}, reverse=True)
    for threshold in thresholds:
        while index < len(rows) and rows[index][0] >= threshold:
            covered += 1
            correct += rows[index][1]
            index += 1
        points.append(CurvePoint(
            threshold=threshold, coverage=covered / len(rows),
            covered_accuracy=correct / covered if covered else None,
            covered=covered, total=len(rows), score_kind=kind))
    return tuple(points)


def select_threshold(scored: ScoredRows, *, target_accuracy: float,
                     split: str = "validation") -> CurvePoint | None:
    """Highest-coverage validation point meeting target accuracy.

    Returns None when no threshold meets the target: abstain-all is
    the honest outcome, not a lowered target.
    """
    if split != "validation":
        raise ValueError("threshold selection requires the validation split")
    if type(target_accuracy) not in (int, float) or not 0.0 < target_accuracy <= 1.0:
        raise ValueError("target_accuracy must lie in (0, 1]")
    candidates = [p for p in coverage_curve(scored)
                  if p.covered_accuracy is not None
                  and p.covered_accuracy >= target_accuracy]
    if not candidates:
        return None
    return max(candidates, key=lambda p: p.coverage)


def decide(score: Score | float, threshold: CurvePoint | Score | float | None) -> bool:
    """Apply a selected point or a numeric cutoff. None abstains on all rows."""
    if threshold is None:
        return False
    if isinstance(threshold, (CurvePoint, Score)):
        kind = score.kind if isinstance(score, Score) else None
        expected = threshold.score_kind if isinstance(threshold, CurvePoint) else threshold.kind
        if kind != expected:
            raise ValueError("score kind differs from threshold")
    if isinstance(threshold, CurvePoint):
        threshold = threshold.threshold
    return _value(score) >= _value(threshold)
