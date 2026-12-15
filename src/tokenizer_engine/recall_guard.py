"""Development-only, accuracy-constrained binary true-positive recall policy.

This is generic score-threshold selection, not a learned word-sense model or
statistical evidence that two strings have equivalent meanings. No test
source or model is opened here. Source IDs/hashes remain caller-supplied.
"""

from dataclasses import dataclass
import hashlib
import json
import math
import re
from typing import Iterable


@dataclass(frozen=True, slots=True)
class ThresholdConfusion:
    threshold: float
    tp: int
    tn: int
    fp: int
    fn: int

    @property
    def positives(self) -> int:
        return self.tp + self.fn

    @property
    def negatives(self) -> int:
        return self.tn + self.fp

    @property
    def correct(self) -> int:
        return self.tp + self.tn

    @property
    def recall(self) -> float:
        return self.tp / self.positives

    @property
    def specificity(self) -> float:
        return self.tn / self.negatives

    @property
    def accuracy(self) -> float:
        return self.correct / (self.positives + self.negatives)

    @property
    def precision(self) -> float | None:
        return self.tp / (self.tp + self.fp) if self.tp + self.fp else None


@dataclass(frozen=True, slots=True)
class GuardedRecallDecision:
    """Immutable original DEV evidence plus exact candidate confusion grid."""

    scope: str
    source_sha256: str
    observations_sha256: str
    observed: int
    min_negative_correct: int
    max_correct_loss: int
    min_true_positive_gain: int
    baseline: ThresholdConfusion
    sweep: tuple[ThresholdConfusion, ...]
    selected: ThresholdConfusion
    admitted: bool
    reason: str  # recall_qualified | no_qualified_dev_cutoff

    @property
    def cutoff(self) -> float:
        return self.selected.threshold


def _confusion(observations: tuple[tuple[float, bool], ...],
               threshold: float) -> ThresholdConfusion:
    tp = tn = fp = fn = 0
    for value, positive in observations:
        selected = value >= threshold
        if positive:
            if selected:
                tp += 1
            else:
                fn += 1
        elif selected:
            fp += 1
        else:
            tn += 1
    return ThresholdConfusion(threshold, tp, tn, fp, fn)


def choose_guarded_recall(
    observations: Iterable[tuple[float, bool]],
    *,
    scope: str,
    source_sha256: str,
    thresholds: tuple[float, ...],
    baseline_cutoff: float,
    min_negative_correct: int,
    max_correct_loss: int,
    min_true_positive_gain: int,
    max_rows: int = 100_000,
) -> GuardedRecallDecision:
    """Freeze a threshold from supplied DEV observations, never a test cohort.

    The caller must attest the DEV source identity; this function validates
    scope syntax and never accesses external source files or gold records.
    Candidates must satisfy ALL three immutable empirical constraints.
    Select most extra true positives, then accuracy, then higher threshold.
    """
    if scope != "dev":
        raise ValueError("threshold fitting is restricted to DEV scope")
    if type(source_sha256) is not str or re.fullmatch(r"[a-f0-9]{64}", source_sha256) is None:
        raise ValueError("invalid original DEV source SHA-256")
    if (type(max_rows) is not int or not 1 <= max_rows <= 1_000_000 or
            not isinstance(thresholds, tuple) or not thresholds or
            len(thresholds) > 101 or
            any(type(x) not in (float, int) or not math.isfinite(x) or
                not 0 <= x <= 1 for x in thresholds) or
            tuple(sorted(set(thresholds))) != thresholds or
            type(baseline_cutoff) not in (float, int) or
            baseline_cutoff not in thresholds):
        raise ValueError("invalid frozen cutoff candidate grid")
    for value in (min_negative_correct, max_correct_loss, min_true_positive_gain):
        if type(value) is not int or value < 0:
            raise ValueError("invalid integer DEV admission guard")
    if min_true_positive_gain < 1:
        raise ValueError("DEV positive recall gain must be nonzero")
    if observations is None:
        raise TypeError("expected DEV score/label observations")
    rows: list[tuple[float, bool]] = []
    for entry in observations:
        if len(rows) >= max_rows:
            raise ValueError("DEV input exceeds bounded observation budget")
        if (type(entry) not in (tuple, list) or len(entry) != 2 or
                type(entry[0]) not in (float, int) or
                not math.isfinite(entry[0]) or not 0 <= entry[0] <= 1 or
                type(entry[1]) is not bool):
            raise ValueError("invalid DEV score/label observation")
        rows.append((float(entry[0]), entry[1]))
    positive_count = sum(y for _, y in rows)
    negatives = len(rows) - positive_count
    if not rows or not positive_count or not negatives:
        raise ValueError("both binary DEV gold classes are required")
    if min_negative_correct > negatives:
        raise ValueError("negative support guard exceeds DEV class size")
    frozen = tuple(rows)
    sweep = tuple(_confusion(frozen, float(value)) for value in thresholds)
    baseline = next(row for row in sweep if row.threshold == baseline_cutoff)
    eligible = tuple(row for row in sweep
                     if row.tn >= min_negative_correct and
                     row.correct >= baseline.correct - max_correct_loss and
                     row.tp >= baseline.tp + min_true_positive_gain)
    if eligible:
        selected = max(eligible, key=lambda x: (x.tp, x.correct, x.threshold))
        admitted, reason = True, "recall_qualified"
    else:
        selected, admitted, reason = baseline, False, "no_qualified_dev_cutoff"
    raw = json.dumps(frozen, ensure_ascii=False, separators=(",", ":"),
                     allow_nan=False).encode("utf-8")
    return GuardedRecallDecision(
        scope, source_sha256, hashlib.sha256(raw).hexdigest(),
        len(frozen), min_negative_correct, max_correct_loss,
        min_true_positive_gain, baseline, sweep, selected, admitted, reason,
    )
