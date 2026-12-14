"""Compile original binary gold/ID evidence once for multiple model predictions.

Opt-in EXP029 standard-library primitive. It never reads a source file,
downloads data, trains a model, mutates historical WSD007 behavior, or creates
a process-global cache. Every derived identity and its one-time cost are
caller-owned, public and inspectable.
"""
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
import hashlib
import json
from types import MappingProxyType

from .context_pair import PairOutcome
from .paired_binary_eval import BinaryEvaluationSnapshot


@dataclass(frozen=True, slots=True)
class CompiledBinaryGoldCohort:
    """Immutable original gold labels and canonical ID ordering for reuse.

    The scope and gold hash are copied from a caller-owned WSD007 snapshot.
    `index_by_case_id` is a public read-only mapping from exact original ID
    to its *original* source-order index; sorted IDs are retained separately.
    Construct this via compile_binary_gold_cohort, not an arbitrary dataclass.
    """
    scope: str
    case_ids: tuple[str, ...]
    gold: tuple[bool, ...]
    sorted_case_ids: tuple[str, ...]
    index_by_case_id: Mapping[str, int] = field(repr=False, compare=False)
    gold_sha256: str

    @property
    def size(self) -> int:
        return len(self.case_ids)


def compile_binary_gold_cohort(
    original: BinaryEvaluationSnapshot,
) -> CompiledBinaryGoldCohort:
    """Precompute ID ordering and exact gold once, with no source re-iteration."""
    if type(original) is not BinaryEvaluationSnapshot:
        raise TypeError("expected an original prepared binary evaluation snapshot")
    source = original.cases
    if type(source) is not tuple or not source or len(source) != len(original.by_case_id):
        raise ValueError("invalid original binary source dimensions")
    ids: list[str] = []
    gold: list[bool] = []
    index: dict[str, int] = {}
    for position, row in enumerate(source):
        if (type(row) is not PairOutcome or
                type(row.case_id) is not str or
                type(row.gold_same) is not bool or
                (row.predicted_same is not None and
                 type(row.predicted_same) is not bool) or
                row.case_id in index):
            raise ValueError("malformed original binary source evidence")
        if original.by_case_id.get(row.case_id) != row:
            raise ValueError("source map no longer matches original observations")
        ids.append(row.case_id)
        gold.append(row.gold_same)
        index[row.case_id] = position
    # This one-time integrity check rejects forged/altered gold SHA values.
    # It does NOT run on every model after the source has been compiled.
    sorted_ids = tuple(sorted(index))
    fingerprint = hashlib.sha256(json.dumps(tuple((
        case_id, gold[index[case_id]],
    ) for case_id in sorted_ids), ensure_ascii=False,
        separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()
    if fingerprint != original.gold_sha256:
        raise ValueError("source gold fingerprint mismatches original observations")
    return CompiledBinaryGoldCohort(
        original.scope, tuple(ids), tuple(gold),
        sorted_ids, MappingProxyType(index), fingerprint,
    )


def prepare_predictions_for_cohort(
    source: CompiledBinaryGoldCohort,
    predictions: Iterable[bool | None],
    *,
    max_model_predictions: int = 1_000_000,
) -> BinaryEvaluationSnapshot:
    """Read model outputs exactly once and reuse exact original ID/gold evidence.

    The returned object is the **same public WSD007 snapshot type**, with
    matching original source-order cases and exact SHA-256 decision identity.
    Unlike repeated `prepare_binary_evaluation` per model, no gold hashing,
    source-ID sorting or original case/label validation is repeated here.
    """
    if type(source) is not CompiledBinaryGoldCohort:
        raise TypeError("expected caller-owned CompiledBinaryGoldCohort")
    if type(max_model_predictions) is not int or not 1 <= max_model_predictions <= 1_000_000:
        raise ValueError("invalid model prediction budget")
    if source.size > max_model_predictions:
        raise ValueError("budget_exceeded: binary model predictions")
    if not isinstance(predictions, Iterable) or isinstance(predictions, (str, bytes)):
        raise TypeError("predictions must be an iterable of exact optional Booleans")
    # Explicit indexed access preserves original source order and ensures the
    # iterable cannot silently truncate or add an extra unobserved model case.
    iterator = iter(predictions)
    cases: list[PairOutcome] = []
    indexed: dict[str, PairOutcome] = {}
    for case_id, gold in zip(source.case_ids, source.gold):
        try:
            prediction = next(iterator)
        except StopIteration as exc:
            raise ValueError("missing binary prediction for original case") from exc
        if prediction is not None and type(prediction) is not bool:
            raise ValueError("binary model prediction must be bool or None")
        row = PairOutcome(case_id, gold, prediction)
        cases.append(row)
        indexed[case_id] = row
    if next(iterator, _SENTINEL) is not _SENTINEL:
        raise ValueError("extra model prediction beyond original source cohort")
    if len(cases) != source.size:
        raise AssertionError("source case accounting changed")
    # Reuse precompiled original canonical order. This must be exactly the
    # WSD007 JSON encoding (no normalization or float/probability coercion).
    digest = hashlib.sha256(json.dumps(tuple((
        case_id,
        indexed[case_id].gold_same,
        indexed[case_id].predicted_same,
    ) for case_id in source.sorted_case_ids),
        ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")).hexdigest()
    return BinaryEvaluationSnapshot(
        source.scope, tuple(cases), MappingProxyType(indexed),
        source.gold_sha256, digest,
    )


_SENTINEL = object()
