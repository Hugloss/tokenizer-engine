"""Opt-in post-selection reliability veto with reusable family evidence.

WSD004 is conservative source auditing, NOT probability calibration or a
learned Swedish-language model. WSD001/002/003 remain independent baselines.
The original text, model output and all source evidence remain inspectable.
"""

from dataclasses import dataclass, replace
import hashlib
import json
import math
from types import MappingProxyType
from typing import Iterable, Mapping

from .learned_gate import FamilyModel, GatePolicy, Selection
from .selection_bridge import GatedRoute, route_learned
from .sense_fusion import SenseCandidate, TextSpan
from .sense_router import ContextDocument, EvidenceSignal, RoutedDecision


@dataclass(frozen=True, slots=True)
class ReliabilityPolicy:
    min_supporting: int = 2
    max_opposing: int = 0
    min_strength: float = 1.0
    min_margin: float = 0.25
    reject_unknown: bool = True
    reject_conflicts: bool = True
    positive_weight_only: bool = True

    def __post_init__(self):
        if (type(self.min_supporting) is not int or self.min_supporting < 1 or
                type(self.max_opposing) is not int or self.max_opposing < 0 or
                type(self.min_strength) not in (int, float) or
                not math.isfinite(self.min_strength) or self.min_strength <= 0 or
                type(self.min_margin) not in (int, float) or
                not math.isfinite(self.min_margin) or self.min_margin <= 0 or
                any(type(v) is not bool for v in (
                    self.reject_unknown, self.reject_conflicts,
                    self.positive_weight_only))):
            raise ValueError("invalid WSD004 reliability policy")


@dataclass(frozen=True, slots=True)
class FamilyEvidenceSnapshot:
    """Immutable once-aggregated model-source matrix for multiple policies.

    Matrices are indexed in model sense order, not hardcoded to two classes.
    Model weights are preserved separately from raw strengths; a negative
    learned weight is not evidence that the underlying provider is reliable.
    """
    senses: tuple[str, ...]
    families: tuple[str, ...]
    by_family: Mapping[str, tuple[float, ...]]
    family_weights: Mapping[str, float]
    providers_by_family: Mapping[str, tuple[str, ...]]
    unknown_families: tuple[str, ...]
    signal_count: int
    signal_sha256: str
    training_sha256: str

    def strength(self, family: str, sense_id: str) -> float:
        if family not in self.by_family or sense_id not in self.senses:
            raise ValueError("unknown model family or sense")
        return self.by_family[family][self.senses.index(sense_id)]


@dataclass(frozen=True, slots=True)
class FamilyVote:
    family: str
    highest_sense: str
    highest_strength: float
    runner_strength: float
    learned_weight: float
    status: str


@dataclass(frozen=True, slots=True)
class ReliabilityAudit:
    learned_choice: str | None
    reason: str
    supporting: tuple[str, ...]
    opposing: tuple[str, ...]
    conflicting: tuple[str, ...]
    ignored: tuple[str, ...]
    unknown: tuple[str, ...]
    votes: tuple[FamilyVote, ...]

    @property
    def accepted(self) -> bool:
        return self.reason == "accepted"


@dataclass(frozen=True, slots=True)
class GuardedRoute:
    baseline: GatedRoute
    routed: RoutedDecision
    evidence: FamilyEvidenceSnapshot
    audit: ReliabilityAudit

    @property
    def chosen_sense(self) -> str | None:
        return self.routed.chosen_sense


def _check_model(model: FamilyModel) -> None:
    if (not isinstance(model, FamilyModel) or
            not isinstance(model.senses, tuple) or len(model.senses) < 2 or
            len(set(model.senses)) != len(model.senses) or
            any(type(s) is not str or not s for s in model.senses) or
            not isinstance(model.families, tuple) or not model.families or
            len(set(model.families)) != len(model.families) or
            any(type(s) is not str or not s for s in model.families) or
            not isinstance(model.weights, tuple) or
            not isinstance(model.biases, tuple) or
            len(model.weights) != len(model.families) or
            len(model.biases) != len(model.senses) or
            any(type(w) not in (int, float) or not math.isfinite(w)
                for w in model.weights + model.biases) or
            type(model.training_sha256) is not str or
            not model.training_sha256):
        raise ValueError("invalid family model identity or dimensions")


def prepare_family_evidence(
        model: FamilyModel,
        signals: Iterable[EvidenceSignal]) -> FamilyEvidenceSnapshot:
    """Read the supplied signal iterable once; expose all collapsed strengths.

    Repeated provider names in the same family cannot create extra family
    votes. Unknown families remain separately visible and veto by default.
    The digest identifies these caller declarations, not publisher datasets.
    """
    _check_model(model)
    raw = tuple(signals)
    matrix = {name: [0.0] * len(model.senses) for name in model.families}
    providers: dict[str, set[str]] = {}
    unknown: set[str] = set()
    sense_position = {sense: i for i, sense in enumerate(model.senses)}
    manifest = []
    for item in raw:
        if not isinstance(item, EvidenceSignal) or item.sense_id not in sense_position:
            raise ValueError("unknown or malformed evidence signal")
        for value in (item.sense_id, item.family, item.provider, item.detail):
            if type(value) is not str:
                raise ValueError("signal fields must be plain strings")
            try:
                value.encode("utf-8", errors="strict")
            except UnicodeEncodeError as exc:
                raise ValueError("invalid signal Unicode scalar") from exc
        if (not item.family or not item.provider or
                item.family != item.family.strip() or
                item.provider != item.provider.strip() or
                type(item.strength) not in (int, float) or
                not math.isfinite(item.strength) or item.strength < 0):
            raise ValueError("invalid provider family or signal strength")
        strength = min(float(item.strength), 3.0)
        providers.setdefault(item.family, set()).add(item.provider)
        if item.family in matrix:
            idx = sense_position[item.sense_id]
            matrix[item.family][idx] = max(matrix[item.family][idx], strength)
        else:
            unknown.add(item.family)
        manifest.append((item.sense_id, item.provider, item.family,
                         float(item.strength), item.detail))
    source_bytes = json.dumps(manifest, separators=(",", ":"), ensure_ascii=False,
                              allow_nan=False).encode("utf-8")
    return FamilyEvidenceSnapshot(
        model.senses, model.families,
        MappingProxyType({family: tuple(row) for family, row in matrix.items()}),
        MappingProxyType(dict(zip(model.families, model.weights))),
        MappingProxyType({family: tuple(sorted(names))
                          for family, names in sorted(providers.items())}),
        tuple(sorted(unknown)), len(raw), hashlib.sha256(source_bytes).hexdigest(),
        model.training_sha256,
    )


def guard_selection(selection: Selection, snapshot: FamilyEvidenceSnapshot,
                    policy: ReliabilityPolicy = ReliabilityPolicy()) -> ReliabilityAudit:
    """Evaluate one learned selection using already-derived, immutable evidence.

    No retraining, source re-read, threshold retuning or implicit rewriting.
    This is a conservative heuristic veto, not a population error guarantee.
    """
    if not isinstance(policy, ReliabilityPolicy) or not isinstance(snapshot, FamilyEvidenceSnapshot):
        raise TypeError("expected WSD004 policy and prepared family evidence")
    if (not isinstance(selection, Selection) or
            tuple(s for s, _ in selection.prediction.scores) != snapshot.senses or
            (selection.choice is not None and selection.choice not in snapshot.senses)):
        raise ValueError("learned prediction and snapshot senses do not agree")
    supporting, opposing, conflicting, ignored, votes = [], [], [], [], []
    for family in snapshot.families:
        row = snapshot.by_family[family]
        ranking = sorted(range(len(row)), key=lambda i: (-row[i], i))
        first, second = ranking[:2]
        strongest, runner = row[first], row[second]
        weight = snapshot.family_weights[family]
        if selection.choice is None:
            # There is no selected answer to support or oppose. Keep the
            # family strengths visible without inventing a disagreement.
            status = "not_evaluated"
            ignored.append(family)
        elif policy.positive_weight_only and weight <= 0:
            status = "ignored_nonpositive_weight"
            ignored.append(family)
        elif strongest < policy.min_strength:
            status = "weak"
            ignored.append(family)
        elif strongest - runner < policy.min_margin:
            status = "conflicting"
            conflicting.append(family)
        elif selection.choice == snapshot.senses[first]:
            status = "supporting"
            supporting.append(family)
        else:
            status = "opposing"
            opposing.append(family)
        votes.append(FamilyVote(family, snapshot.senses[first], strongest, runner,
                                weight, status))
    if selection.choice is None:
        reason = "learned_abstention"
    elif policy.reject_unknown and snapshot.unknown_families:
        reason = "unknown_family"
    elif policy.reject_conflicts and conflicting:
        reason = "family_conflict"
    elif len(opposing) > policy.max_opposing:
        reason = "opposing_family"
    elif len(supporting) < policy.min_supporting:
        reason = "insufficient_consensus"
    else:
        reason = "accepted"
    return ReliabilityAudit(selection.choice, reason, tuple(supporting),
                            tuple(opposing), tuple(conflicting), tuple(ignored),
                            snapshot.unknown_families, tuple(votes))


def guard_gated_route(
        baseline: GatedRoute, model: FamilyModel,
        policy: ReliabilityPolicy = ReliabilityPolicy()) -> GuardedRoute:
    """Apply a veto to WSD002's already-computed, context-bound result.

    The raw source signal iterable is NOT called again; evidence comes from
    the existing GatedRoute's inspectable immutable raw tuple.
    """
    _check_model(model)
    if not isinstance(baseline, GatedRoute):
        raise TypeError("expected context-bound GatedRoute")
    if (baseline.training_sha256 != model.training_sha256 or
            baseline.heuristic.text_sha256 != baseline.routed.text_sha256 or
            baseline.heuristic.decision.mention != baseline.routed.decision.mention or
            baseline.learned.choice != baseline.routed.decision.chosen_sense):
        raise ValueError("model identity or routed context differs")
    snapshot = prepare_family_evidence(model, baseline.heuristic.raw_signals)
    audit = guard_selection(baseline.learned, snapshot, policy)
    if audit.accepted:
        routed = baseline.routed
    else:
        decision = replace(baseline.routed.decision, chosen_sense=None,
                           paraphrase=None, reason="reliability_" + audit.reason)
        routed = replace(baseline.routed, decision=decision)
    return GuardedRoute(baseline, routed, snapshot, audit)


def route_guarded(document: ContextDocument, mention: TextSpan,
                  candidates: Iterable[SenseCandidate],
                  signals: Iterable[EvidenceSignal],
                  model: FamilyModel, gate_policy: GatePolicy,
                  reliability_policy: ReliabilityPolicy = ReliabilityPolicy()) -> GuardedRoute:
    """End-to-end opt-in WSD002 choice → WSD004 veto → WSD001 safe renderer."""
    baseline = route_learned(document, mention, candidates, signals, model, gate_policy)
    return guard_gated_route(baseline, model, reliability_policy)
