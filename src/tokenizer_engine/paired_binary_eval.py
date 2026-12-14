"""Immutable, explicit, source-neutral paired binary decision evidence.

Create a caller-owned snapshot ONCE from a bounded iterable of PairOutcome.
All later comparisons use the exposed read-only case index and immutable
original observations, never a hidden model, source rescan or global cache.

This is generic paired binary evaluation, not a Swedish sense classifier,
tokenizer, source-rights validator or calibrated correctness probability.
"""
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from fractions import Fraction
import hashlib
import json
import math
from types import MappingProxyType

from .context_pair import PairOutcome


def _safe_text(value: str, label: str) -> str:
    if type(value) is not str or not value or value != value.strip():
        raise ValueError(f"{label} must be a nonblank exact string")
    try:
        value.encode("utf-8", "strict")
    except UnicodeEncodeError as exc:
        raise ValueError(f"{label} must be valid UTF-8") from exc
    return value


def _hash_records(rows: tuple[tuple, ...]) -> str:
    # Deterministic canonical ID order. No original publisher text is stored
    # or loaded: caller supplied case identifiers and binary decisions only.
    encoded = json.dumps(rows, ensure_ascii=False, separators=(",", ":"),
                         allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True, slots=True)
class BinaryEvaluationSnapshot:
    """One exact original observation set and public immutable O(1) ID lookup."""

    scope: str
    cases: tuple[PairOutcome, ...]
    by_case_id: Mapping[str, PairOutcome] = field(repr=False, compare=False)
    gold_sha256: str
    decision_sha256: str

    @property
    def size(self) -> int:
        return len(self.cases)

    @property
    def case_ids(self) -> tuple[str, ...]:
        """Original order, never silently normalized, sorted or discarded."""
        return tuple(item.case_id for item in self.cases)


@dataclass(frozen=True, slots=True)
class BinaryPairedComparison:
    """Audit-friendly complete-denominator result and exact paired test."""

    scope: str
    total: int
    both_selected: int
    first_only_selected: int
    second_only_selected: int
    both_abstained: int
    both_correct: int
    both_wrong: int
    first_only_correct: int
    second_only_correct: int
    first_correct_total: int
    second_correct_total: int
    exact_two_sided_p: Fraction
    first_gold_sha256: str
    first_decision_sha256: str
    second_decision_sha256: str

    @property
    def paired_discordant_count(self) -> int:
        return self.first_only_correct + self.second_only_correct

    @property
    def exact_two_sided_p_float(self) -> float:
        return float(self.exact_two_sided_p)

    @property
    def net_second_minus_first(self) -> int:
        return self.second_correct_total - self.first_correct_total


def prepare_binary_evaluation(
    rows: Iterable[PairOutcome], scope: str, *, max_rows: int = 100_000,
    max_case_id_utf8_bytes: int = 512,
) -> BinaryEvaluationSnapshot:
    """Consume caller input **exactly once**, bounded and fail-closed.

    No source file, tokenizer, corpus or model is ever opened here. Snapshot
    metadata and `by_case_id` are publicly inspectable. A repeated consumer
    can reuse them without re-iterating rows.
    """
    _safe_text(scope, "source scope")
    if type(max_rows) is not int or not 1 <= max_rows <= 1_000_000:
        raise ValueError("max_rows must be a plain integer in 1..1000000")
    if (type(max_case_id_utf8_bytes) is not int
            or not 1 <= max_case_id_utf8_bytes <= 8192):
        raise ValueError("invalid case-ID byte budget")
    if not isinstance(rows, Iterable):
        raise TypeError("expected an iterable of typed PairOutcome rows")
    observed: list[PairOutcome] = []
    indexed: dict[str, PairOutcome] = {}
    for item in rows:
        if len(observed) >= max_rows:
            raise ValueError("budget_exceeded: paired original observations")
        if type(item) is not PairOutcome or type(item.gold_same) is not bool or (
                item.predicted_same is not None and
                type(item.predicted_same) is not bool):
            raise ValueError("invalid binary original observation")
        case_id = _safe_text(item.case_id, "case ID")
        if len(case_id.encode("utf-8")) > max_case_id_utf8_bytes:
            raise ValueError("budget_exceeded: case ID UTF-8 bytes")
        if case_id in indexed:
            raise ValueError("duplicate original case ID")
        observed.append(item)
        indexed[case_id] = item
    if not observed:
        raise ValueError("at least one original binary observation required")
    frozen = tuple(observed)
    sorted_rows = tuple(sorted(indexed))
    gold = _hash_records(tuple((case_id, indexed[case_id].gold_same)
                               for case_id in sorted_rows))
    decisions = _hash_records(tuple((
        case_id, indexed[case_id].gold_same,
        indexed[case_id].predicted_same,
    ) for case_id in sorted_rows))
    return BinaryEvaluationSnapshot(scope, frozen, MappingProxyType(indexed),
                                    gold, decisions)


def compare_binary_evaluations(
    first: BinaryEvaluationSnapshot, second: BinaryEvaluationSnapshot,
    *, max_exact_discordants: int = 2048,
) -> BinaryPairedComparison:
    """Exact same-case paired audit; no second source walk or hidden cache.

    McNemar's two-sided binomial comparison is defined **only** on jointly
    selected cases. First-only/second-only selections and abstentions retain
    full original denominators. A two-sided probability is exposed exactly
    as a Fraction instead of silently rounding an extremely small p to 0.
    """
    if type(first) is not BinaryEvaluationSnapshot or (
            type(second) is not BinaryEvaluationSnapshot):
        raise TypeError("both inputs must be explicit prepared binary evidence")
    if (type(max_exact_discordants) is not int or
            not 1 <= max_exact_discordants <= 8192):
        raise ValueError("invalid exact paired discordance budget")
    if (first.scope != second.scope or first.size != second.size or
            first.gold_sha256 != second.gold_sha256 or
            set(first.by_case_id) != set(second.by_case_id)):
        raise ValueError("pair comparison requires identical source scope, IDs and gold")
    both_selected = first_only_selected = second_only_selected = both_abstained = 0
    both_correct = both_wrong = first_only_correct = second_only_correct = 0
    first_correct_total = second_correct_total = 0
    for original in first.cases:
        match = second.by_case_id.get(original.case_id)
        if match is None or match.gold_same is not original.gold_same:
            raise ValueError("pair comparison source label/ID mismatch")
        a, b = original.predicted_same, match.predicted_same
        first_correct_total += int(a is not None and a is original.gold_same)
        second_correct_total += int(b is not None and b is original.gold_same)
        if a is None:
            if b is None:
                both_abstained += 1
            else:
                second_only_selected += 1
        elif b is None:
            first_only_selected += 1
        else:
            both_selected += 1
            ca, cb = a is original.gold_same, b is original.gold_same
            if ca and cb:
                both_correct += 1
            elif ca:
                first_only_correct += 1
            elif cb:
                second_only_correct += 1
            else:
                both_wrong += 1
    n = first_only_correct + second_only_correct
    if n > max_exact_discordants:
        raise ValueError("budget_exceeded: exact paired binomial tail")
    numerator = min(2*sum(math.comb(n, k)
                          for k in range(min(first_only_correct,
                                             second_only_correct)+1)), 1 << n)
    exact_p = Fraction(numerator, 1 << n)
    return BinaryPairedComparison(
        first.scope, first.size, both_selected, first_only_selected,
        second_only_selected, both_abstained,
        both_correct, both_wrong, first_only_correct, second_only_correct,
        first_correct_total, second_correct_total, exact_p,
        first.gold_sha256, first.decision_sha256, second.decision_sha256,
    )
