"""Task-neutral, source-bound contextual *pairwise* same-sense evaluation.

This does not infer a meaning, authorize paraphrases, load a dataset, or
relabel a binary same/different annotation as a lexical sense identity.
The caller supplies TWO independently context-bound WSD predictions and
one explicit shared sense inventory. All public APIs are standard-library.
"""

from dataclasses import dataclass, field
import hashlib
import json
import math
from types import MappingProxyType
from typing import Iterable, Mapping

from .sense_fusion import TextSpan
from .sense_router import ContextDocument, RoutedDecision


@dataclass(frozen=True, slots=True, init=False)
class SenseInventory:
    """Explicit shared sense set and version, reusable across pair requests.

    This is a caller *declaration*, not a proof that a model was trained on
    these senses. Models built from distinct lexical taxonomies must not
    compare their labels merely because labels are equal strings.
    """

    senses: tuple[str, ...]
    version: str
    lookup: frozenset[str]
    sha256: str

    def __init__(self, senses: Iterable[str], version: str):
        entries = tuple(senses)
        if (len(entries) < 2 or any(type(s) is not str or not s or
                                     not s.strip() or s != s.strip()
                                     for s in entries) or
                len(set(entries)) != len(entries) or
                type(version) is not str or not version or version != version.strip()):
            raise ValueError("invalid shared sense inventory")
        try:
            for value in entries + (version,):
                value.encode("utf-8", "strict")
        except UnicodeEncodeError as exc:
            raise ValueError("invalid inventory Unicode") from exc
        original = json.dumps([version, entries], ensure_ascii=False,
                              separators=(",", ":"), allow_nan=False).encode("utf-8")
        object.__setattr__(self, "senses", entries)
        object.__setattr__(self, "version", version)
        object.__setattr__(self, "lookup", frozenset(entries))
        object.__setattr__(self, "sha256", hashlib.sha256(original).hexdigest())


@dataclass(frozen=True, slots=True)
class ContextualSense:
    document: ContextDocument
    mention: TextSpan
    routed: RoutedDecision

    def __post_init__(self):
        if not isinstance(self.document, ContextDocument):
            raise TypeError("context must be a ContextDocument")
        self.document.require_mention(self.mention)
        if (not isinstance(self.routed, RoutedDecision) or
                self.routed.text_sha256 != self.document.sha256 or
                self.routed.decision.mention != self.mention):
            raise ValueError("stale or mismatched context-bound sense decision")


@dataclass(frozen=True, slots=True)
class PairSensePrediction:
    same: bool | None
    reason: str
    left_sense: str | None
    right_sense: str | None
    inventory_sha256: str
    left_text_sha256: str
    right_text_sha256: str

    @property
    def abstained(self) -> bool:
        return self.same is None


def compare_contextual_senses(left: ContextualSense,
                              right: ContextualSense,
                              inventory: SenseInventory) -> PairSensePrediction:
    """Compare already chosen contextual senses with a *shared* declared ID set.

    If either WSD decision abstains, the pair abstains. Never confuse
    binary WiC labels with ground-truth per-occurrence lexical sense IDs.
    """
    if not isinstance(left, ContextualSense) or not isinstance(right, ContextualSense):
        raise TypeError("both inputs must be context-bound original senses")
    if not isinstance(inventory, SenseInventory):
        raise TypeError("explicit shared SenseInventory required")
    a, b = left.routed.chosen_sense, right.routed.chosen_sense
    if (a is not None and a not in inventory.lookup) or (b is not None and b not in inventory.lookup):
        raise ValueError("sense ID absent from declared shared inventory")
    if a is None or b is None:
        same, reason = None, "missing_contextual_sense"
    else:
        same, reason = a == b, "compared"
    return PairSensePrediction(same, reason, a, b, inventory.sha256,
                               left.document.sha256, right.document.sha256)


@dataclass(frozen=True, slots=True)
class PairOutcome:
    case_id: str
    gold_same: bool
    predicted_same: bool | None


@dataclass(frozen=True, slots=True)
class PairScore:
    total: int
    selected: int
    abstained: int
    correct: int
    errors: int
    coverage: float
    selected_accuracy: float | None
    correct_overall: float
    positive_total: int
    negative_total: int
    positive_selected: int
    negative_selected: int
    positive_correct: int
    negative_correct: int
    selected_accuracy_wilson95: tuple[float, float] | None

    @property
    def complete_accuracy(self) -> float | None:
        """Only defined when no predictions abstained."""
        return self.selected_accuracy if self.abstained == 0 else None


def _wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n < 1:
        raise ValueError("Wilson interval needs selected observations")
    p = k / n
    z2 = z*z
    center = (p + z2/(2*n))/(1+z2/n)
    half = z*math.sqrt(p*(1-p)/n + z2/(4*n*n))/(1+z2/n)
    return max(0.0, center-half), min(1.0, center+half)


def score_pair_outcomes(outcomes: Iterable[PairOutcome]) -> PairScore:
    """Preserve every case and abstention; no tuning or hidden filtered rows."""
    rows = tuple(outcomes)
    if not rows:
        raise ValueError("pair score requires nonempty cohort")
    seen: set[str] = set()
    for row in rows:
        if (not isinstance(row, PairOutcome) or
                type(row.case_id) is not str or not row.case_id or
                row.case_id in seen or type(row.gold_same) is not bool or
                row.predicted_same is not None and type(row.predicted_same) is not bool):
            raise ValueError("duplicate or malformed pair outcome")
        seen.add(row.case_id)
    selected = tuple(row for row in rows if row.predicted_same is not None)
    n = len(rows)
    correct = sum(row.predicted_same == row.gold_same for row in selected)
    p = sum(row.gold_same for row in rows)
    ps = sum(row.gold_same for row in selected)
    pc = sum(row.gold_same and row.predicted_same is True for row in selected)
    nc = sum(not row.gold_same and row.predicted_same is False for row in selected)
    return PairScore(
        total=n, selected=len(selected), abstained=n-len(selected),
        correct=correct, errors=len(selected)-correct,
        coverage=len(selected)/n,
        selected_accuracy=correct/len(selected) if selected else None,
        correct_overall=correct/n,
        positive_total=p, negative_total=n-p,
        positive_selected=ps, negative_selected=len(selected)-ps,
        positive_correct=pc, negative_correct=nc,
        selected_accuracy_wilson95=_wilson(correct, len(selected)) if selected else None,
    )
