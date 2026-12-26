"""Representation contract v0: the shared linguistic output types.

Every producer in this package (compound analysis today; morphology,
semantics, variation and segmentation later) emits these types, and every
consumer (classification, evaluation) reads them, instead of each module
inventing its own span/decision/abstention shape. The contract is additive:
existing module APIs are unchanged.

Design decisions (A5 spec, accepted 2026-12-22):

- Generic ``Annotation`` with per-kind validated attribute schemas, not a
  typed payload class per kind (D1).
- Ranked hypotheses only in v0; a full lattice is a reserved minor-version
  extension whose edge vocabulary is fixed here (D2).
- ``RelationAssertion`` is in v0, extending the ``sense_lexicon`` relation
  kinds with ``abbreviation`` and ``antonym`` (D3).
- Unknown kinds and reason codes are preserved and flagged
  (``is_registered``), never silently dropped (D4).
- ``SourceText.language`` is optional and caller-declared, never inferred
  (D5).
- Annotations have no IDs in v0; identity is (span, kind, label) within a
  decision (D6).

Invariants that need the source text (offset consistency, partition
tiling) are checked by ``validate(source)``; construction checks
everything that is local to the value. Scores are labelled by kind and
are never probabilities unless ``kind="probability"`` carries a
calibration receipt reference. Abstention is a structural policy outcome,
not calibrated confidence.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from dataclasses import dataclass, field
from typing import Mapping

CONTRACT_VERSION = "0.1.0"

STATUSES = frozenset(("accepted", "abstained", "partial", "unknown", "empty"))

SCORE_KINDS = frozenset((
    "log_weight", "heuristic_strength", "boundary_marginal", "probability",
))

ORIGINS = frozenset(("caller_supplied", "reviewed", "derived", "heuristic"))

RELATION_KINDS = frozenset((
    "synonym", "related", "broader", "narrower", "derivational",
    "abbreviation", "antonym",
))

# Kind registry: kind -> allowed attribute keys. Adding a kind is a minor
# contract version; removing or redefining one is major. Unknown kinds are
# accepted and flagged (D4) so newer producers do not break older
# consumers, but their attributes are unvalidated by definition.
KIND_ATTRIBUTES: Mapping[str, frozenset] = {
    "word": frozenset(),
    "sentence": frozenset(),
    "compound.piece": frozenset(("linker", "edit", "unknown")),
    "compound.whole": frozenset(),
    "morpheme": frozenset(("role",)),
    "lemma": frozenset(),
    "identifier": frozenset(("identifier.type",)),
    "mwe": frozenset(),
    "negation.cue": frozenset(),
    "negation.scope": frozenset(),
    "sense.mention": frozenset(),
    "variant.candidate": frozenset(("channel",)),
    "historical.candidate": frozenset(("language", "period", "relation")),
    "segment.candidate": frozenset(),
    "unknown": frozenset(),
}
KINDS = frozenset(KIND_ATTRIBUTES)

# Reason-code registry. Producers map their internal strings onto these;
# specifics belong in Decision.reason_detail, which consumers never parse.
REASON_CODES = frozenset((
    "accepted", "whole_vs_part_clash", "conflicting_evidence",
    "conflicting_senses", "insufficient_evidence", "insufficient_consensus",
    "low_support", "no_candidate", "no_evidence", "unknown_constituent",
    "protected_literal", "family_conflict", "learned_abstention",
    "truncated_candidates",
))

Scalar = str | int | float | bool


def _check_text(value: object, name: str) -> str:
    if type(value) is not str:
        raise TypeError(f"{name} must be a plain string")
    try:
        value.encode("utf-8", errors="strict")
    except UnicodeEncodeError as exc:
        raise ValueError(f"{name} contains a lone surrogate") from exc
    return value


def _check_name(value: object, name: str) -> str:
    _check_text(value, name)
    if not value or value != value.strip():
        raise ValueError(f"{name} must be nonempty without outer whitespace")
    return value  # type: ignore[return-value]


def fingerprint_config(config: Mapping[str, Scalar]) -> str:
    """Stable SHA-256 of a producer configuration mapping.

    Two runs whose output-affecting configuration differs must produce
    different fingerprints, so a payload alone identifies how it was made.
    """
    canonical = json.dumps(
        dict(sorted(config.items())), ensure_ascii=False,
        separators=(",", ":"), sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class SourceText:
    """The immutable original text every assertion points into."""

    text: str
    language: str | None = None
    sha256: str = field(default="", compare=True)

    def __post_init__(self) -> None:
        _check_text(self.text, "text")
        if self.language is not None:
            _check_name(self.language, "language")
        digest = hashlib.sha256(self.text.encode("utf-8")).hexdigest()
        if self.sha256 != "" and self.sha256 != digest:
            raise ValueError("sha256 does not match text")
        object.__setattr__(self, "sha256", digest)

    @property
    def codepoint_length(self) -> int:
        return len(self.text)

    @property
    def byte_length(self) -> int:
        return len(self.text.encode("utf-8"))

    def byte_offset(self, codepoint_offset: int) -> int:
        if type(codepoint_offset) is not int or not 0 <= codepoint_offset <= len(self.text):
            raise ValueError("codepoint offset out of range")
        return len(self.text[:codepoint_offset].encode("utf-8"))


@dataclass(frozen=True)
class Span:
    """Half-open [start, end) region with codepoint and byte offsets.

    Surface text is derived from the source, never stored, so it cannot
    drift from the offsets.
    """

    start: int
    end: int
    byte_start: int
    byte_end: int

    def __post_init__(self) -> None:
        for name in ("start", "end", "byte_start", "byte_end"):
            value = getattr(self, name)
            if type(value) is not int or value < 0:
                raise ValueError(f"span {name} must be a nonnegative int")
        if self.end < self.start or self.byte_end < self.byte_start:
            raise ValueError("span end precedes start")
        if (self.end == self.start) != (self.byte_end == self.byte_start):
            raise ValueError("codepoint and byte emptiness disagree")

    @classmethod
    def of(cls, source: SourceText, start: int, end: int) -> "Span":
        return cls(start, end, source.byte_offset(start),
                   source.byte_offset(end))

    @property
    def is_empty(self) -> bool:
        return self.start == self.end

    def surface(self, source: SourceText) -> str:
        self.validate(source)
        return source.text[self.start:self.end]

    def validate(self, source: SourceText) -> None:
        if self.end > source.codepoint_length:
            raise ValueError("span exceeds source text")
        if (self.byte_start != source.byte_offset(self.start)
                or self.byte_end != source.byte_offset(self.end)):
            raise ValueError("byte offsets inconsistent with codepoint offsets")


def _score_value(value: float) -> float:
    # Check the range before converting. An oversized int would otherwise
    # raise OverflowError in both float() and math.isfinite().
    if type(value) not in (int, float) or not abs(value) <= sys.float_info.max:
        raise ValueError("score value must be a finite number")
    return float(value)


@dataclass(frozen=True)
class Score:
    """A labelled score. Different kinds are never comparable."""

    value: float
    kind: str
    calibration_ref: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "value", _score_value(self.value))
        _check_name(self.kind, "score kind")
        if self.kind in ("probability", "boundary_marginal") and not 0 <= self.value <= 1:
            raise ValueError(f"{self.kind} must lie in [0, 1]")
        if self.kind == "probability" and not self.calibration_ref:
            raise ValueError(
                "probability scores require a calibration receipt reference")
        if self.calibration_ref is not None:
            _check_name(self.calibration_ref, "calibration_ref")

    @property
    def is_registered(self) -> bool:
        return self.kind in SCORE_KINDS


@dataclass(frozen=True)
class Provenance:
    """Who produced an assertion, from what, under which configuration."""

    origin: str = "derived"
    source_id: str = ""
    source_sha256: str | None = None
    producer: str = ""
    producer_version: str = ""
    config_fingerprint: str = ""

    def __post_init__(self) -> None:
        _check_name(self.origin, "origin")
        if self.origin not in ORIGINS:
            raise ValueError(f"unknown origin {self.origin!r}")
        for name in ("source_id", "producer", "producer_version",
                     "config_fingerprint"):
            _check_text(getattr(self, name), name)
        if self.source_sha256 is not None:
            _check_name(self.source_sha256, "source_sha256")


@dataclass(frozen=True)
class Evidence:
    """One piece of supporting evidence.

    ``family`` is the independence group: evidence sharing a derivation
    family is one vote, however many channels report it.
    """

    source: str
    family: str
    kind: str
    strength: Score | None = None
    detail: str = ""
    provenance: Provenance = field(default_factory=Provenance)

    def __post_init__(self) -> None:
        _check_name(self.source, "evidence source")
        _check_name(self.family, "evidence family")
        _check_name(self.kind, "evidence kind")
        _check_text(self.detail, "evidence detail")


@dataclass(frozen=True)
class Annotation:
    """One linguistic assertion about a span (D1, D6: no IDs in v0)."""

    kind: str
    span: Span
    label: str | None = None
    attributes: tuple[tuple[str, Scalar], ...] = ()
    provenance: Provenance = field(default_factory=Provenance)

    def __post_init__(self) -> None:
        _check_name(self.kind, "annotation kind")
        if self.label is not None:
            _check_text(self.label, "annotation label")
        object.__setattr__(self, "attributes", tuple((k, v) for k, v in self.attributes))
        keys = [key for key, _ in self.attributes]
        if keys != sorted(set(keys)):
            raise ValueError("attribute keys must be unique and sorted")
        for key, value in self.attributes:
            _check_name(key, "attribute key")
            if type(value) not in (str, int, float, bool):
                raise ValueError("attribute values must be scalars")
            if type(value) is float and not math.isfinite(value):
                raise ValueError("attribute float values must be finite")
            if type(value) is str:
                _check_text(value, "attribute value")
        allowed = KIND_ATTRIBUTES.get(self.kind)
        if allowed is not None and not set(keys) <= allowed:
            raise ValueError(
                f"attributes {sorted(set(keys) - allowed)} not allowed "
                f"for kind {self.kind!r}")

    @property
    def is_registered(self) -> bool:
        return self.kind in KINDS

    def attribute(self, key: str, default: Scalar | None = None) -> Scalar | None:
        for name, value in self.attributes:
            if name == key:
                return value
        return default

    @property
    def attributes_dict(self) -> dict[str, Scalar]:
        return dict(self.attributes)

    def validate(self, source: SourceText) -> None:
        self.span.validate(source)


@dataclass(frozen=True)
class Hypothesis:
    """A ranked candidate analysis of a span.

    ``partition=True`` hypotheses tile their span exactly with annotation
    spans, in order, without gaps or overlaps. ``partition=False`` is a
    layer: annotations may overlap. ``rank`` is the 0-based position in
    the decision's alternatives, or -1 for a safe hypothesis that is not
    among the alternatives.
    """

    span: Span
    annotations: tuple[Annotation, ...]
    partition: bool
    score: Score | None = None
    rank: int = 0

    def __post_init__(self) -> None:
        object.__setattr__(self, "annotations", tuple(self.annotations))
        if type(self.partition) is not bool:
            raise TypeError("partition must be a bool")
        if type(self.rank) is not int or self.rank < -1:
            raise ValueError("rank must be an int >= -1")

    def _matches_ranked(self, other: "Hypothesis") -> bool:
        # Python considers True, 1 and 1.0 equal. A reference to a ranked
        # annotation must also agree on each scalar's wire type.
        return self is other or (self == other and all(
            type(value) is type(other_value)
            for left, right in zip(self.annotations, other.annotations)
            for (_, value), (_, other_value) in zip(left.attributes, right.attributes)))

    def validate(self, source: SourceText) -> None:
        self.span.validate(source)
        for annotation in self.annotations:
            annotation.validate(source)
            if not (self.span.start <= annotation.span.start
                    and annotation.span.end <= self.span.end):
                raise ValueError("annotation escapes hypothesis span")
        if self.partition:
            cursor = self.span.start
            byte_cursor = self.span.byte_start
            for annotation in self.annotations:
                if (annotation.span.start != cursor
                        or annotation.span.byte_start != byte_cursor):
                    raise ValueError("partition does not tile its span")
                cursor = annotation.span.end
                byte_cursor = annotation.span.byte_end
            if cursor != self.span.end or byte_cursor != self.span.byte_end:
                raise ValueError("partition does not cover its span")


@dataclass(frozen=True)
class Decision:
    """The unit consumers receive: safe output plus ranked hypotheses."""

    span: Span
    status: str
    safe: Hypothesis
    suggested: Hypothesis
    alternatives: tuple[Hypothesis, ...] = ()
    reason: str = "accepted"
    reason_detail: str = ""
    evidence: tuple[Evidence, ...] = ()
    provenance: Provenance = field(default_factory=Provenance)

    def __post_init__(self) -> None:
        object.__setattr__(self, "alternatives", tuple(self.alternatives))
        object.__setattr__(self, "evidence", tuple(self.evidence))
        if (self.status == "empty") != self.span.is_empty:
            raise ValueError("empty status requires and identifies an empty span")
        if self.status not in STATUSES:
            raise ValueError(f"unknown status {self.status!r}")
        _check_name(self.reason, "reason")
        if (self.status == "accepted") != (self.reason == "accepted"):
            raise ValueError("reason 'accepted' iff status 'accepted'")
        _check_text(self.reason_detail, "reason_detail")
        ranks = [hypothesis.rank for hypothesis in self.alternatives]
        if ranks != list(range(len(ranks))):
            raise ValueError("alternative ranks must be 0..n-1 in order")
        if self.alternatives and self.safe.rank != -1 and (
                self.safe.rank >= len(self.alternatives)
                or not self.safe._matches_ranked(self.alternatives[self.safe.rank])):
            raise ValueError("safe rank does not identify its alternative")
        if self.alternatives and not self.suggested._matches_ranked(self.alternatives[0]):
            raise ValueError("suggested must be the rank-0 alternative")
        for hypothesis in (self.safe, self.suggested, *self.alternatives):
            if hypothesis.span != self.span:
                raise ValueError("hypothesis span differs from decision span")

    @property
    def abstained(self) -> bool:
        return self.status == "abstained"

    @property
    def reason_is_registered(self) -> bool:
        return self.reason in REASON_CODES

    def validate(self, source: SourceText) -> None:
        self.span.validate(source)
        for hypothesis in (self.safe, self.suggested, *self.alternatives):
            hypothesis.validate(source)


@dataclass(frozen=True)
class Transformation:
    """A normalization/rewrite step; derived text is a separate source."""

    original_span: Span
    replacement: str
    rule_id: str
    reversible: bool
    provenance: Provenance = field(default_factory=Provenance)

    def __post_init__(self) -> None:
        _check_text(self.replacement, "replacement")
        _check_name(self.rule_id, "rule_id")
        if type(self.reversible) is not bool:
            raise TypeError("reversible must be a bool")

    def validate(self, source: SourceText) -> None:
        self.original_span.validate(source)


@dataclass(frozen=True)
class RelationAssertion:
    """Directional semantic relation; direct edges only (D3).

    Transitive closure and expansion policy are consumer decisions, never
    baked into the assertion.
    """

    source_label: str
    target_label: str
    kind: str
    context_span: Span | None = None
    provenance: Provenance = field(default_factory=Provenance)
    context: str | None = None
    sense_id: str | None = None

    def __post_init__(self) -> None:
        _check_name(self.source_label, "source_label")
        _check_name(self.target_label, "target_label")
        _check_name(self.kind, "relation kind")
        if self.context is not None:
            _check_name(self.context, "context")
        if self.sense_id is not None:
            _check_name(self.sense_id, "sense_id")

    @property
    def is_registered(self) -> bool:
        return self.kind in RELATION_KINDS

    def validate(self, source: SourceText) -> None:
        if self.context_span is not None:
            self.context_span.validate(source)


# --- Compound adapter -------------------------------------------------------
# Duck-typed over compounds.CompoundDecision so this module stays the
# dependency root: producers adapt into the contract, not vice versa.

def _hypothesis_from_analysis(analysis, source: SourceText, rank: int,
                              provenance: Provenance) -> Hypothesis:
    annotations = []
    pieces = analysis.pieces
    for piece in pieces:
        span = Span(piece.start, piece.end, piece.byte_start, piece.byte_end)
        if (len(pieces) == 1 and piece.lexeme is not None
                and analysis.status == "recognized"
                and not piece.edit and not piece.linker):
            kind = "compound.whole"
            attributes: tuple[tuple[str, Scalar], ...] = ()
        else:
            kind = "compound.piece"
            attrs: dict[str, Scalar] = {}
            if piece.linker:
                attrs["linker"] = piece.linker
            if piece.edit:
                attrs["edit"] = piece.edit
            if piece.lexeme is None:
                attrs["unknown"] = True
            attributes = tuple(sorted(attrs.items()))
        annotations.append(Annotation(
            kind=kind, span=span, label=piece.lexeme,
            attributes=attributes, provenance=provenance))
    hypothesis = Hypothesis(
        span=Span.of(source, 0, source.codepoint_length),
        annotations=tuple(annotations), partition=True,
        score=Score(analysis.score, "log_weight"), rank=rank)
    hypothesis.validate(source)
    return hypothesis


def decision_from_compound(compound_decision, *, language: str | None = None,
                           provenance: Provenance | None = None,
                           ) -> tuple[SourceText, Decision]:
    """Adapt a ``compounds.CompoundDecision`` into the contract.

    Returns the source and the decision so offsets can be validated and
    surfaces derived. The compound score is a ``log_weight``: relative
    ranking weight, not a probability.
    """
    source = SourceText(compound_decision.word, language=language)
    prov = provenance or Provenance(
        origin="derived", producer="tokenizer_engine.compounds")
    alternatives = tuple(
        _hypothesis_from_analysis(analysis, source, rank, prov)
        for rank, analysis in enumerate(compound_decision.alternatives))
    suggested = alternatives[0] if alternatives else _hypothesis_from_analysis(
        compound_decision.suggested, source, 0, prov)
    if compound_decision.safe == compound_decision.suggested and alternatives:
        safe = suggested
    else:
        safe_rank = next(
            (rank for rank, analysis in enumerate(compound_decision.alternatives)
             if analysis == compound_decision.safe), -1)
        safe = _hypothesis_from_analysis(
            compound_decision.safe, source, safe_rank, prov)

    suggested_status = compound_decision.suggested.status
    if compound_decision.abstained:
        status, reason = "abstained", "whole_vs_part_clash"
        detail = ("known whole word also segments as a compound; "
                  "safe output keeps the unsplit form")
    elif suggested_status == "recognized":
        status, reason, detail = "accepted", "accepted", ""
    elif suggested_status == "partial":
        status, reason = "partial", "unknown_constituent"
        detail = "one constituent is out of lexicon; known pieces identified"
    elif suggested_status == "empty":
        status, reason, detail = "empty", "no_evidence", "empty input"
    else:
        status, reason = "unknown", "no_candidate"
        detail = "no lexical analysis; safe output is the whole surface"

    evidence = () if status == "empty" else (Evidence(
        source="compound_lattice", family="caller_lexicon",
        kind="compound_analysis",
        detail="caller-supplied lexicon weights; not dictionary truth",
        provenance=prov),)
    decision = Decision(
        span=Span.of(source, 0, source.codepoint_length), status=status,
        safe=safe, suggested=suggested, alternatives=alternatives,
        reason=reason, reason_detail=detail, evidence=evidence,
        provenance=prov)
    decision.validate(source)
    return source, decision
