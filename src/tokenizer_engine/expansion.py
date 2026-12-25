"""Selective expansion policy (D3) over the D1 relation schema.

Expansion traverses only synonym/abbreviation edges in their asserted
direction and context scope. Related, antonym and hierarchical edges
never expand. The policy abstains -- returns the original term alone
with a named reason -- when eligible targets conflict across contexts
or when only ineligible evidence exists. Unconditional expansion
(every relation kind, transitive) is provided only as the named
losing baseline for fixtures/ablations, never as a default.
Precision/recall on admitted lexicon data (D2/B5) remains the gate.
"""
from __future__ import annotations

from dataclasses import dataclass

from .semantic_relations import RelationSet


@dataclass(frozen=True)
class Expansion:
    term: str
    expanded: tuple[str, ...]  # original first, then eligible targets
    status: str  # expanded | abstained | no_evidence
    reason: str


def expand(relations: RelationSet, term: str, *,
           context: str | None = None) -> Expansion:
    # Raw outgoing edges: RelationSet.outgoing(context=None) would hide
    # context-scoped edges, which this policy must see to abstain on.
    outgoing = tuple(r for r in relations.relations if r.source == term)
    if not outgoing:
        return Expansion(term, (term,), "no_evidence", "no_relations")
    eligible = [r for r in outgoing
                if r.expansion_eligible and r.applies_in(context)]
    scoped_out = [r for r in outgoing
                  if r.expansion_eligible and not r.applies_in(context)]
    if eligible:
        targets = tuple(dict.fromkeys(r.target for r in eligible))
        return Expansion(term, (term, *targets), "expanded",
                         "eligible_synonym_or_abbreviation")
    if scoped_out:
        return Expansion(term, (term,), "abstained",
                         "eligible_only_in_other_context")
    return Expansion(term, (term,), "abstained",
                     "only_ineligible_relations")


def expand_unconditional_baseline(
        relations: RelationSet, term: str) -> tuple[str, ...]:
    """Losing baseline: every kind, transitive. Fixtures/ablations only."""
    seen, frontier = [term], [term]
    while frontier:
        current = frontier.pop()
        for relation in relations.outgoing(current):
            if relation.target not in seen:
                seen.append(relation.target)
                frontier.append(relation.target)
    return tuple(seen)
