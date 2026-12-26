"""Reversible normalization trace for spelling variants (E1).

Adapts ``SpellingVariantIndex.lookup`` into the representation
contract. The original surface is always the safe output and is never
replaced: trusted forms and heuristic candidates ride along as
suggested/alternative hypotheses plus reversible ``Transformation``
records naming the evidence channel and edits. Applying a
transformation is a consumer decision; the trace round-trips to the
exact original by construction (original span + surface preserved).

Audit note (E1): the underlying index already preserves the original,
only exact/normalized/reviewed-alias evidence can populate
``trusted_form``, and heuristic keys are explicitly not identities or
probabilities. What was missing was the contract-shaped trace; the
evidence itself remains authored-fixture level until admitted
spelling data (B7) exists.
"""
from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import quote

from .contract import (
    Annotation, Decision, Evidence, Hypothesis, Provenance, Score,
    SourceText, Span, Transformation)
from .spelling_variants import SpellingCandidate, SpellingLookup, SpellingVariantIndex


@dataclass(frozen=True)
class SpellingTrace:
    source: SourceText
    decision: Decision
    transformations: tuple[Transformation, ...]

    def round_trip(self) -> str:
        """The exact original surface, recovered from the trace."""
        span = self.decision.safe.annotations[0].span
        return self.source.text[span.start:span.end]


def _hypothesis(source: SourceText, form: str, rank: int,
                provenance: Provenance,
                score: Score | None = None) -> Hypothesis:
    span = Span.of(source, 0, source.codepoint_length)
    hypothesis = Hypothesis(
        span=span,
        annotations=(Annotation(kind="word", span=span, label=form,
                                provenance=provenance),),
        partition=True, score=score, rank=rank)
    hypothesis.validate(source)
    return hypothesis


def _rule_id(candidate: SpellingCandidate) -> str:
    # Caller-defined channel and edit names may contain separators or spaces.
    # Keep each edit attached to the channel that supplied it.
    def encode(name: str) -> str:
        return quote(name, safe="", errors="surrogatepass")

    parts = []
    for evidence in candidate.evidence:
        parts.append(f"{evidence.kind}:{encode(evidence.channel)}")
        parts.extend(f"query:{encode(edit)}" for edit in evidence.query_edits)
        parts.extend(f"vocabulary:{encode(edit)}" for edit in evidence.vocabulary_edits)
    return "+".join(parts)


def trace_lookup(lookup: SpellingLookup, *,
                 language: str | None = None) -> SpellingTrace:
    source = SourceText(lookup.original, language=language)
    provenance = Provenance(
        origin="heuristic",
        producer="tokenizer_engine.spelling_variants.SpellingVariantIndex")
    span = Span.of(source, 0, source.codepoint_length)

    alternatives = tuple(
        _hypothesis(
            source, candidate.form, rank, provenance,
            score=Score(-candidate.evidence[0].priority,
                        "heuristic_strength"))
        for rank, candidate in enumerate(lookup.candidates))
    safe = _hypothesis(source, lookup.original, -1, provenance)
    if lookup.trusted_form is not None:
        status, reason = "accepted", "accepted"
        suggested = next(
            (h for h in alternatives
             if h.annotations[0].label == lookup.trusted_form),
            _hypothesis(source, lookup.trusted_form, 0, provenance))
        if lookup.original == lookup.trusted_form:
            safe = suggested
    elif lookup.candidates:
        status = "abstained"
        reason = ("ambiguous_spelling" if lookup.reason.startswith("ambiguous")
                  else "heuristic_only")
        suggested = alternatives[0]
    else:
        status, reason = "unknown", "no_candidate"
        suggested = safe

    transformations = tuple(
        Transformation(
            original_span=span,
            replacement=candidate.form,
            rule_id=_rule_id(candidate),
            reversible=True,
            provenance=provenance)
        for candidate in lookup.candidates
        if candidate.form != lookup.original)

    evidence = (Evidence(
        source="spelling_variant_index", family="caller_vocabulary",
        kind="spelling_evidence",
        detail="heuristic keys retrieve candidates, not identities",
        provenance=provenance),)
    if lookup.truncated:
        evidence += (Evidence(
            source="spelling_variant_index", family="caller_vocabulary",
            kind="truncated_candidates",
            detail=f"returned {len(alternatives)} of {lookup.total_candidates} candidates",
            provenance=provenance),)
    decision = Decision(
        span=span, status=status, safe=safe, suggested=suggested,
        alternatives=alternatives, reason=reason,
        reason_detail=f"spelling lookup reason: {lookup.reason}",
        evidence=evidence, provenance=provenance)
    decision.validate(source)
    return SpellingTrace(source, decision, transformations)


def trace_word(index: SpellingVariantIndex, word: str, *,
               language: str | None = None) -> SpellingTrace:
    return trace_lookup(index.lookup(word), language=language)
