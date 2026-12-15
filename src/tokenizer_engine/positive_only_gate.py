"""Positive-only, calibration-scoped score admission with explicit abstention.

A false "same meaning" claim can enable unsafe synonym expansion. This
API chooses only calibrated *candidate* positive evidence or abstains.
It never infers "different", does not read a source corpus, and cannot
authenticate a caller's partition/scope declaration by itself.
"""

from dataclasses import dataclass
import hashlib
import json
import math
import re
from typing import Iterable


@dataclass(frozen=True, slots=True)
class PositiveCutoffCount:
    cutoff: float
    tp: int
    fp: int
    positive_total: int
    negative_total: int

    @property
    def selected(self) -> int:
        return self.tp + self.fp

    @property
    def abstained(self) -> int:
        return self.positive_total + self.negative_total - self.selected

    @property
    def precision(self) -> float | None:
        return self.tp / self.selected if self.selected else None

    @property
    def false_discovery_fraction(self) -> float | None:
        return self.fp / self.selected if self.selected else None

    @property
    def positive_coverage(self) -> float:
        return self.tp / self.positive_total


@dataclass(frozen=True, slots=True)
class PositiveOnlySelection:
    scope: str
    source_sha256: str
    observations_sha256: str
    observed: int
    max_false_discovery_fraction: float
    min_selected: int
    min_positive_support: int
    candidate_curve: tuple[PositiveCutoffCount, ...]
    selected: PositiveCutoffCount | None
    reason: str  # selected_calibration_policy | no_qualified_positive_cutoff

    @property
    def cutoff(self) -> float | None:
        return self.selected.cutoff if self.selected is not None else None


def positive_only_decision(score: float, cutoff: float | None) -> bool | None:
    """Return only True (candidate equivalence) or None (abstention).

    Never returns False, so a low score cannot masquerade as an attested
    different-sense judgment. Caller must still require reviewed evidence.
    """
    if type(score) not in (int, float) or not math.isfinite(score) or not 0 <= score <= 1:
        raise ValueError("invalid bounded score")
    if cutoff is None:
        return None
    if type(cutoff) not in (int, float) or not math.isfinite(cutoff) or not 0 <= cutoff <= 1:
        raise ValueError("invalid positive cutoff")
    return True if score >= cutoff else None


def choose_positive_only_cutoff(
    observations: Iterable[tuple[float, bool]],
    *,
    scope: str,
    source_sha256: str,
    cutoffs: tuple[float, ...],
    min_selected: int,
    max_false_discovery_fraction: float,
    min_positive_support: int,
    max_rows: int = 100_000,
) -> PositiveOnlySelection:
    """Choose one positive-only cutoff from CALIBRATION evidence only.

    Source/scope strings are caller assertions, not dataset authentication.
    Choose most correct positive selections, then highest precision, then
    highest threshold (conservative ties). No admissible cutoff = abstain all.
    """
    if scope != "calibration":
        raise ValueError("positive-only tuning is calibration-scope only")
    if type(source_sha256) is not str or re.fullmatch(r"[a-f0-9]{64}", source_sha256) is None:
        raise ValueError("invalid original calibration source SHA256")
    if (type(max_rows) is not int or not 1 <= max_rows <= 1_000_000 or
            not isinstance(cutoffs, tuple) or not cutoffs or len(cutoffs) > 101 or
            any(type(x) not in (float, int) or not math.isfinite(x) or
                not 0 <= x <= 1 for x in cutoffs) or
            tuple(sorted(set(cutoffs))) != cutoffs):
        raise ValueError("invalid fixed positive-cutoff grid")
    if (type(min_selected) is not int or min_selected < 1 or
            type(min_positive_support) is not int or min_positive_support < 1 or
            type(max_false_discovery_fraction) not in (float, int) or
            not math.isfinite(max_false_discovery_fraction) or
            not 0 <= max_false_discovery_fraction <= 1):
        raise ValueError("invalid calibration empirical precision safeguards")
    rows = []
    for item in observations:
        if len(rows) >= max_rows:
            raise ValueError("calibration observation budget exceeded")
        if (type(item) not in (tuple, list) or len(item) != 2 or
                type(item[0]) not in (float, int) or
                not math.isfinite(item[0]) or not 0 <= item[0] <= 1 or
                type(item[1]) is not bool):
            raise ValueError("invalid calibration score/Boolean label")
        rows.append((float(item[0]), item[1]))
    positive = sum(y for _, y in rows)
    negative = len(rows) - positive
    if not rows or not positive or not negative:
        raise ValueError("both calibration label classes required")
    frozen = tuple(rows)
    curve = tuple(PositiveCutoffCount(
        float(c),
        sum(value >= c and truth for value, truth in frozen),
        sum(value >= c and not truth for value, truth in frozen),
        positive, negative,
    ) for c in cutoffs)
    eligible = tuple(row for row in curve
                     if row.selected >= min_selected and
                     row.tp >= min_positive_support and
                     row.false_discovery_fraction is not None and
                     row.false_discovery_fraction <= max_false_discovery_fraction)
    if eligible:
        chosen = max(eligible, key=lambda x: (x.tp, x.precision, x.cutoff))
        reason = "selected_calibration_policy"
    else:
        chosen = None
        reason = "no_qualified_positive_cutoff"
    raw = json.dumps(frozen, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":"), allow_nan=False).encode("utf-8")
    return PositiveOnlySelection(
        scope, source_sha256, hashlib.sha256(raw).hexdigest(),
        len(frozen), float(max_false_discovery_fraction),
        min_selected, min_positive_support, curve, chosen, reason,
    )
