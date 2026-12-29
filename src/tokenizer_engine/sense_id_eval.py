"""Per-occurrence sense-ID evaluation (issue #162, protocol in
``docs/SENSE_ID_EVALUATION_PROTOCOL.md``).

Evaluation machinery only: it scores a caller-supplied predictor
against caller-supplied gold sense IDs, one occurrence at a time
(D7, :mod:`tokenizer_engine.occurrences`). It ships no cohort, no
sense inventory and no model, and an authored-fixture run is
exploratory by construction -- held-out accuracy requires an
admitted untouched cohort under the protocol's gates.

Metrics, exactly as pre-registered:

- **Primary:** per-occurrence sense-ID accuracy over *all*
  occurrences (abstention counts as not correct), with a Wilson
  95% interval.
- **Coverage:** fraction answered; covered accuracy over
  answered occurrences only.
- **Abstention curve (D8):** :func:`abstention.coverage_curve`
  over scored answers with full-cohort coverage. Unscored answers do not
  enter the curve (the curve is ``None`` when any answered row
  lacks a score), and threshold selection is the caller's job on
  a separate validation cohort.
- **Secondary:** per-sense accuracy and gold->predicted
  confusion counts. Binary same/different agreement is a separate diagnostic.
"""
from __future__ import annotations

import math
from collections import Counter, defaultdict
from dataclasses import dataclass, replace

from .abstention import CurvePoint, coverage_curve
from .contract import Score, _check_name, _check_text
from .occurrences import Occurrence, find_occurrences


@dataclass(frozen=True)
class SenseIdCase:
    """One text with gold sense IDs aligned to its occurrences."""

    text: str
    surface: str
    gold: tuple[str, ...]

    def __post_init__(self) -> None:
        _check_text(self.text, "text")
        _check_name(self.surface, "surface")
        if isinstance(self.gold, (str, bytes)):
            raise ValueError("expected a sequence of sense IDs")
        object.__setattr__(self, "gold", tuple(self.gold))
        if not self.gold:
            raise ValueError("each case needs a labelled occurrence")
        for sense_id in self.gold:
            _check_name(sense_id, "gold sense id")


@dataclass(frozen=True)
class SenseIdPrediction:
    """One occurrence prediction; ``sense_id=None`` abstains."""

    sense_id: str | None
    score: float | None = None

    def __post_init__(self) -> None:
        if self.sense_id is not None:
            _check_name(self.sense_id, "sense id")
        if self.score is not None and (
                type(self.score) not in (int, float)
                or not math.isfinite(self.score)):
            raise ValueError("score must be a finite number or None")


@dataclass(frozen=True)
class OccurrenceOutcome:
    case_index: int
    occurrence: Occurrence
    gold: str
    prediction: SenseIdPrediction

    @property
    def correct(self) -> bool:
        return (self.prediction.sense_id is not None
                and self.prediction.sense_id == self.gold)

    @property
    def abstained(self) -> bool:
        return self.prediction.sense_id is None


@dataclass(frozen=True)
class SenseIdReport:
    outcomes: tuple[OccurrenceOutcome, ...]
    accuracy: float | None
    accuracy_interval: tuple[float, float] | None
    coverage: float | None
    covered_accuracy: float | None
    per_sense_accuracy: dict[str, float]
    confusion: dict[tuple[str, str], int]
    curve: tuple[CurvePoint, ...] | None
    top_pair_confusion: dict[str, dict[tuple[str, str], int]]
    inventory_checked: bool

    @property
    def total(self) -> int:
        return len(self.outcomes)

    @property
    def answered(self) -> int:
        return sum(1 for o in self.outcomes if not o.abstained)


def _wilson(correct: int, total: int, z: float = 1.959964) -> tuple[float, float]:
    p = correct / total
    denom = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / denom
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def evaluate_sense_ids(cases, predict, *, inventory=None,
                       require_unique_occurrences=False) -> SenseIdReport:
    """Score ``predict`` (occurrence, text, surface) -> SenseIdPrediction.

    The callback receives only the sentence and sentence-local offsets
    and index. Outcomes retain document-relative coordinates.

    Gold alignment is checked before any prediction is made: the
    number of gold IDs must equal the number of occurrences found
    in the text, so a misaligned cohort fails closed. Receipt producers
    can also reject repeated document spans before exposing any sentence.
    """
    if not callable(predict):
        raise TypeError("predict must be callable")
    allowed = None
    if inventory is not None:
        allowed = {}
        for surface, values in inventory.items():
            _check_name(surface, "inventory surface")
            if isinstance(values, (str, bytes)):
                raise ValueError("expected sense ID collection")
            allowed[surface] = frozenset(_check_name(v, "inventory ID") for v in values)
    seen = set()
    prepared: list[tuple[SenseIdCase, tuple[Occurrence, ...]]] = []
    for case in cases:
        if not isinstance(case, SenseIdCase):
            raise TypeError("expected SenseIdCase inputs")
        if allowed is not None and not set(case.gold) <= allowed.get(case.surface, frozenset()):
            raise ValueError("gold outside sense inventory")
        occurrences = find_occurrences(case.text, case.surface)
        if len(occurrences) != len(case.gold):
            raise ValueError(
                f"gold has {len(case.gold)} sense IDs but "
                f"{len(occurrences)} occurrences of {case.surface!r}")
        if require_unique_occurrences:
            for occurrence in occurrences:
                key = (case.text, occurrence.start, occurrence.end)
                if key in seen:
                    raise ValueError("repeated occurrence")
                seen.add(key)
        prepared.append((case, occurrences))
    if not prepared:
        raise ValueError("empty cohort")
    outcomes: list[OccurrenceOutcome] = []
    for case_index, (case, occurrences) in enumerate(prepared):
        sentence_start = None
        for occurrence, gold in zip(occurrences, case.gold, strict=True):
            if occurrence.sentence_start != sentence_start:
                sentence_start = occurrence.sentence_start
                local_index = 0
            sentence = occurrence.context(case.text)
            local = replace(occurrence, index=local_index,
                            start=occurrence.start - sentence_start,
                            end=occurrence.end - sentence_start,
                            sentence_start=0, sentence_end=len(sentence))
            local_index += 1
            prediction = predict(local, sentence, case.surface)
            if not isinstance(prediction, SenseIdPrediction):
                raise TypeError("predict must return SenseIdPrediction")
            if (allowed is not None and prediction.sense_id is not None
                    and prediction.sense_id not in allowed[case.surface]):
                raise ValueError("prediction outside sense inventory")
            outcomes.append(OccurrenceOutcome(
                case_index, occurrence, gold, prediction))
    total = len(outcomes)
    correct = sum(o.correct for o in outcomes)
    answered = [o for o in outcomes if not o.abstained]
    per_sense: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for outcome in outcomes:
        per_sense[outcome.gold][1] += 1
        if outcome.correct:
            per_sense[outcome.gold][0] += 1
    confusion = Counter(
        (o.gold, o.prediction.sense_id) for o in outcomes
        if not o.abstained and not o.correct)
    curve = None
    if answered and all(o.prediction.score is not None for o in answered):
        curve = coverage_curve(
            [(Score(o.prediction.score, "heuristic_strength"), o.correct)
             for o in answered])
        curve = tuple(replace(p, coverage=p.covered / total, total=total) for p in curve)
    frequencies = defaultdict(Counter)
    errors = defaultdict(Counter)
    for o in outcomes:
        surface = prepared[o.case_index][0].surface
        frequencies[surface][o.gold] += 1
        if not o.abstained and not o.correct:
            errors[surface][o.gold, o.prediction.sense_id] += 1
    pairs = {}
    for surface, counts in frequencies.items():
        if len(counts) >= 2:
            a, b = sorted(counts, key=lambda sense: (-counts[sense], sense))[:2]
            pairs[surface] = {(a, b): errors[surface][a, b], (b, a): errors[surface][b, a]}
    return SenseIdReport(
        top_pair_confusion=pairs, inventory_checked=allowed is not None,
        outcomes=tuple(outcomes),
        accuracy=correct / total,
        accuracy_interval=_wilson(correct, total),
        coverage=len(answered) / total,
        covered_accuracy=(sum(o.correct for o in answered) / len(answered)
                          if answered else None),
        per_sense_accuracy={sense: hits / seen
                            for sense, (hits, seen) in sorted(per_sense.items())},
        confusion=dict(sorted(confusion.items())),
        curve=curve,
    )


@dataclass(frozen=True)
class PairAgreement:
    """Derived binary same/different diagnostic (secondary metric).

    A pair is judged "same" when both predicted sense IDs are
    present and equal. Pairs with any abstention are excluded from
    the accuracy denominator and reported separately -- abstaining
    is not evidence of difference. This can never substitute for
    the per-occurrence sense-ID accuracy: it is exactly the
    binary reduction the #162 protocol warns against headlining.
    """

    total_pairs: int
    scored_pairs: int
    correct: int
    accuracy: float | None
    same_gold: int
    same_predicted: int


def same_different_agreement(pairs) -> PairAgreement:
    """Score sense-ID prediction pairs as same/different judgements.

    Each pair is ``((gold_a, pred_a), (gold_b, pred_b))`` where a
    prediction is a sense ID or ``None`` (abstention).
    """
    pairs = list(pairs)
    if not pairs:
        raise ValueError("empty pair cohort")
    scored = correct = same_gold = same_predicted = 0
    for (gold_a, pred_a), (gold_b, pred_b) in pairs:
        if gold_a == gold_b:
            same_gold += 1
        if pred_a is None or pred_b is None:
            continue
        scored += 1
        predicted_same = pred_a == pred_b
        if predicted_same:
            same_predicted += 1
        if predicted_same == (gold_a == gold_b):
            correct += 1
    return PairAgreement(
        total_pairs=len(pairs), scored_pairs=scored, correct=correct,
        accuracy=correct / scored if scored else None,
        same_gold=same_gold, same_predicted=same_predicted)
