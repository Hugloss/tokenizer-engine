"""Abstention calibration (D8): coverage/accuracy machinery.

Given scored decisions (score, correct) from a validation cohort,
sweep abstention thresholds and report coverage vs covered accuracy.
Threshold selection happens on validation only; applying a threshold
chosen on the test cohort is test-set fitting and this module offers
no helper for it. Scores are whatever labelled kind the producer
emitted (heuristic_strength, log_weight); they are never treated as
probabilities. Real calibration needs untouched data per D5 audit.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class CurvePoint:
    threshold: float
    coverage: float        # fraction not abstained
    covered_accuracy: float | None  # None when coverage is 0
    covered: int
    total: int


def coverage_curve(
        scored: Iterable[tuple[float, bool]]) -> tuple[CurvePoint, ...]:
    rows = sorted(scored, key=lambda row: -row[0])
    if not rows:
        raise ValueError("empty scored cohort")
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
            covered=covered, total=len(rows)))
    return tuple(points)


def select_threshold(scored: Iterable[tuple[float, bool]], *,
                     target_accuracy: float) -> CurvePoint | None:
    """Highest-coverage validation point meeting target accuracy.

    Returns None when no threshold meets the target: abstain-all is
    the honest outcome, not a lowered target.
    """
    if not 0.0 < target_accuracy <= 1.0:
        raise ValueError("target_accuracy must lie in (0, 1]")
    candidates = [p for p in coverage_curve(scored)
                  if p.covered_accuracy is not None
                  and p.covered_accuracy >= target_accuracy]
    if not candidates:
        return None
    return max(candidates, key=lambda p: p.coverage)


def decide(score: float, threshold: float) -> bool:
    """True = answer, False = abstain."""
    return score >= threshold
