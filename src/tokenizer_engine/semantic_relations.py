"""Semantic relation schema (D1): directional, context-scoped.

Schema and policy predicates only -- no lexicon ingestion (D2), no
expansion (D3), no Swedish accuracy claim. The guard encoded here:
**related is not synonym.** Only ``synonym`` and ``abbreviation``
relations are expansion-eligible, and only in their asserted
direction and context scope; ``related``, ``antonym`` and the
hierarchical kinds never expand by default. Direction is explicit:
``broader`` asserted A->B does not imply anything about B->A beyond
its inverse kind, which must be asserted separately to be used.
"""
from __future__ import annotations

from dataclasses import dataclass

from .contract import RelationAssertion

RELATION_KINDS = frozenset((
    "synonym", "broader", "narrower", "related", "abbreviation",
    "antonym",
))
INVERSE = {
    "synonym": "synonym",
    "broader": "narrower",
    "narrower": "broader",
    "related": "related",
    "abbreviation": "abbreviation",
    "antonym": "antonym",
}
EXPANSION_ELIGIBLE = frozenset(("synonym", "abbreviation"))


@dataclass(frozen=True)
class SemanticRelation:
    """One directed, optionally context-scoped semantic relation.

    ``context`` scopes the assertion (domain, register, sense id);
    an unscoped relation claims general validity and should be rare
    for anything but true synonyms. ``sense_id`` pins which sense of
    the source is meant where an inventory exists.
    """

    source: str
    target: str
    kind: str
    context: str | None = None
    sense_id: str | None = None

    def __post_init__(self) -> None:
        if self.kind not in RELATION_KINDS:
            raise ValueError(f"unknown semantic relation {self.kind!r}")
        for name in ("source", "target"):
            value = getattr(self, name)
            if type(value) is not str or not value or value != value.strip():
                raise ValueError(f"{name} must be a nonempty trimmed string")
        if self.source == self.target and self.kind != "synonym":
            raise ValueError("reflexive relation only meaningful as synonym")

    @property
    def expansion_eligible(self) -> bool:
        """May D3-style expansion traverse this edge as asserted?"""
        return self.kind in EXPANSION_ELIGIBLE

    def inverse(self) -> "SemanticRelation":
        """The inverse assertion; using it is a separate decision."""
        return SemanticRelation(
            source=self.target, target=self.source,
            kind=INVERSE[self.kind], context=self.context)

    def applies_in(self, context: str | None) -> bool:
        return self.context is None or self.context == context

    def to_relation_assertion(self) -> RelationAssertion:
        return RelationAssertion(
            kind=self.kind,
            source_label=self.source,
            target_label=self.target,
        )


@dataclass(frozen=True)
class RelationSet:
    """Asserted relations; lookup never traverses transitively."""

    relations: tuple[SemanticRelation, ...] = ()

    def outgoing(self, source: str, *, kind: str | None = None,
                 context: str | None = None) -> tuple[SemanticRelation, ...]:
        return tuple(
            r for r in self.relations
            if r.source == source
            and (kind is None or r.kind == kind)
            and r.applies_in(context))

    def expansion_targets(self, source: str, *,
                          context: str | None = None) -> tuple[str, ...]:
        """Direct expansion-eligible targets only: no related, no
        antonym, no hierarchy, no transitive closure."""
        return tuple(
            r.target for r in self.outgoing(source, context=context)
            if r.expansion_eligible)
