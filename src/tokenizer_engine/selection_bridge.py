"""Connect a learned evidence gate to WSD001, without bypassing safe templates.

This wrapper does not produce evidence, trained models or synonym dictionaries.
It exposes the heuristic reference and learned selection as distinct outputs.
"""

from dataclasses import dataclass, replace
from typing import Iterable

from .learned_gate import FamilyModel, GatePolicy, Selection
from .sense_fusion import SenseCandidate, TextSpan
from .sense_router import (
    ContextDocument, EvidenceSignal, RoutedDecision, route_evidence,
)


@dataclass(frozen=True)
class GatedRoute:
    heuristic: RoutedDecision
    learned: Selection
    routed: RoutedDecision
    training_sha256: str


def route_learned(document: ContextDocument, mention: TextSpan,
                  candidates: Iterable[SenseCandidate],
                  signals: Iterable[EvidenceSignal],
                  model: FamilyModel, policy: GatePolicy) -> GatedRoute:
    """Keep the heuristic reference intact, then separately apply a gate.

    This is **NOT** a calibrated semantic probability nor a synonym guarantee.
    Call render_approved(document, [answer.routed], templates) to separately
    check exact surface forms, optional following words and document identity.
    """
    if not isinstance(model, FamilyModel) or not isinstance(policy, GatePolicy):
        raise TypeError("expected FamilyModel and GatePolicy")
    alternatives = tuple(candidates)
    provided = tuple(signals)
    if len(alternatives) != len(model.senses) or {c.sense_id for c in alternatives} != set(model.senses):
        raise ValueError("candidate IDs must match the learned model senses")
    reference = route_evidence(document, mention, alternatives, provided)
    learned = model.select(provided, policy)
    chosen = learned.choice
    paraphrase = next((c.paraphrase for c in alternatives if c.sense_id == chosen), None)
    decision = replace(reference.decision, chosen_sense=chosen, paraphrase=paraphrase,
                       reason="learned_selected" if chosen else "learned_" + learned.reason)
    return GatedRoute(reference, learned, replace(reference, decision=decision),
                      model.training_sha256)
