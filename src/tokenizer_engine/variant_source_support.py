"""Task-neutral source-to-document postings over prepared variant retrieval.

Targets within one uncertain spelling source are alternatives, not independent
votes. Consumers may combine document supports with their own metadata, but
this package does not choose labels or resolve conflicts.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from types import MappingProxyType
from typing import Iterable, Mapping

from .variant_retrieval import (
    LexicalToken, PreparedVariantQuery, TermKey, VariantRetrievalIndex,
)


@dataclass(frozen=True)
class SupportTarget:
    target: TermKey
    document_indices: tuple[int, ...]
    idf: float
    priority: int
    channel: str


@dataclass(frozen=True)
class SupportGroup:
    source: TermKey
    kind: str
    targets: tuple[SupportTarget, ...]
    document_indices: tuple[int, ...]  # union, not one vote per alternative


@dataclass(frozen=True)
class SupportOmission:
    source: TermKey
    reason: str


@dataclass(frozen=True)
class PreparedSourceSupport:
    query: PreparedVariantQuery
    groups: tuple[SupportGroup, ...]
    omissions: tuple[SupportOmission, ...]


class VariantSourceSupportIndex:
    """Compile typed document postings once from an existing retrieval index."""

    def __init__(self, retrieval: VariantRetrievalIndex) -> None:
        if type(retrieval) is not VariantRetrievalIndex:
            raise TypeError("expected fitted VariantRetrievalIndex")
        self._retrieval = retrieval
        postings: dict[TermKey, list[int]] = defaultdict(list)
        for i, terms in enumerate(retrieval.document_terms):
            for term in terms:
                postings[term].append(i)
        self._postings = MappingProxyType({term: tuple(indices) for term, indices in postings.items()})

    @property
    def postings(self) -> Mapping[TermKey, tuple[int, ...]]:
        return self._postings

    def prepare_query(self, tokens: Iterable[LexicalToken], *,
                      max_candidates: int = 16) -> PreparedSourceSupport:
        """One original preparation; reusable support sets, no label decisions."""
        q = self._retrieval.prepare_query(tokens, max_candidates=max_candidates)
        groups = []
        omissions = []
        weights = self._retrieval.idf_weights
        for term in sorted(q.exact_terms):
            weight = weights[term]
            if weight <= 0:
                omissions.append(SupportOmission(term, "zero_idf"))
                continue
            docs = self._postings[term]
            target = SupportTarget(term, docs, weight, 0, "typed_exact")
            groups.append(SupportGroup(term, "exact", (target,), docs))
        for group in q.groups:
            if group.truncated:
                omissions.append(SupportOmission(group.source, "truncated_candidates"))
                continue
            targets = []
            union = set()
            for candidate in group.candidates:
                target = ("word", candidate.form)
                if target in q.exact_terms or weights[target] <= 0:
                    continue
                docs = self._postings[target]
                evidence = candidate.evidence[0]
                targets.append(SupportTarget(target, docs, weights[target],
                                             evidence.priority, evidence.channel))
                union.update(docs)
            if targets:
                groups.append(SupportGroup(group.source, "variant", tuple(targets),
                                           tuple(sorted(union))))
            else:
                omissions.append(SupportOmission(group.source, "no_independent_positive_target"))
        return PreparedSourceSupport(
            q, tuple(sorted(groups, key=lambda group: group.source)),
            tuple(sorted(omissions, key=lambda omission: omission.source)),
        )
