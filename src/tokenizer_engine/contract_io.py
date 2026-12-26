"""Canonical JSON serialization for the representation contract (A7).

Envelope shape (A5 spec section 7)::

    {
      "contract_version": "0.1.0",
      "producer": {"name": ..., "version": ..., "config_fingerprint": ...},
      "source": {"text": ..., "sha256": ..., "language": ...},
      "decisions": [...],
      "relations": [...],
      "transformations": [...]
    }

Rules:

- Canonical form: UTF-8, sorted keys, no insignificant whitespace,
  shortest round-trip float repr (``json`` default), non-ASCII kept
  literal. ``dumps`` output is the hashed form; receipts cite
  ``payload_sha256`` of it.
- Round-trip identity: ``dumps(loads(dumps(payload))) == dumps(payload)``
  and parsed values equal the originals.
- Parsing validates every contract invariant (offsets against the
  source, partition tiling, status/reason consistency, score rules) and
  rejects violations with ``ContractFormatError`` naming the JSON path.
  A span ``surface`` convenience field, when present, must match the
  source text at its offsets.
- Unknown fields are preserved verbatim (as canonical JSON) at every
  object level within the same contract major version, and re-emitted
  on serialization, so newer producers do not break older consumers.
  Unknown kinds/reason codes are likewise preserved and flagged by the
  contract types themselves.
- A payload whose ``contract_version`` major differs from the accepted
  major is rejected loudly; consumers pin what they accept via
  ``loads(..., accept_major=...)``.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass

from .contract import (
    CONTRACT_VERSION, Annotation, Decision, Evidence, Hypothesis,
    Provenance, RelationAssertion, Score, SourceText, Span, Transformation, _score_value,
)

__all__ = [
    "ContractFormatError", "ContractPayload", "dumps", "loads",
    "payload_sha256",
]


class ContractFormatError(ValueError):
    """Payload violates the contract; message names the JSON path."""


def _canonical(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"),
                      sort_keys=True, allow_nan=False)


def payload_sha256(canonical_text: str) -> str:
    return hashlib.sha256(canonical_text.encode("utf-8")).hexdigest()


# Unknown-field preservation: extensions are (key, canonical-JSON-value)
# pairs, sorted by key, carried alongside each parsed object.
Extensions = tuple  # tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class ContractPayload:
    source: SourceText
    decisions: tuple[Decision, ...] = ()
    relations: tuple[RelationAssertion, ...] = ()
    transformations: tuple[Transformation, ...] = ()
    producer_name: str = ""
    producer_version: str = ""
    config_fingerprint: str = ""
    contract_version: str = CONTRACT_VERSION
    # Extension fields preserved from parsing, keyed by object path.
    # Paths use the envelope structure, e.g. "decisions[0].safe" or "" for
    # the envelope itself. Values are (key, canonical JSON) pairs.
    extensions: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = ()

    def __post_init__(self) -> None:
        # Validation and serialization both traverse these collections.
        # Consume any one-shot inputs exactly once, before either pass.
        for name in ("decisions", "relations", "transformations"):
            object.__setattr__(self, name, tuple(getattr(self, name)))
        object.__setattr__(self, "extensions", tuple(
            (path, tuple((key, raw) for key, raw in pairs))
            for path, pairs in self.extensions))

    def extension_map(self) -> dict[str, tuple[tuple[str, str], ...]]:
        return dict(self.extensions)


# --- Serialization ----------------------------------------------------------

def _span_dict(span: Span, source: SourceText) -> dict:
    return {
        "start": span.start, "end": span.end,
        "byte_start": span.byte_start, "byte_end": span.byte_end,
        "surface": source.text[span.start:span.end],
    }


def _score_dict(score: Score) -> dict:
    out = {"value": score.value, "kind": score.kind}
    if score.calibration_ref is not None:
        out["calibration_ref"] = score.calibration_ref
    return out


def _provenance_dict(provenance: Provenance) -> dict:
    out = {
        "origin": provenance.origin,
        "source_id": provenance.source_id,
        "producer": provenance.producer,
        "producer_version": provenance.producer_version,
        "config_fingerprint": provenance.config_fingerprint,
    }
    if provenance.source_sha256 is not None:
        out["source_sha256"] = provenance.source_sha256
    return out


def _annotation_dict(annotation: Annotation, source: SourceText) -> dict:
    return {
        "kind": annotation.kind,
        "span": _span_dict(annotation.span, source),
        "label": annotation.label,
        "attributes": dict(annotation.attributes),
        "provenance": _provenance_dict(annotation.provenance),
    }


def _hypothesis_dict(hypothesis: Hypothesis, source: SourceText) -> dict:
    return {
        "span": _span_dict(hypothesis.span, source),
        "annotations": [_annotation_dict(a, source)
                        for a in hypothesis.annotations],
        "partition": hypothesis.partition,
        "score": _score_dict(hypothesis.score) if hypothesis.score else None,
        "rank": hypothesis.rank,
    }


def _evidence_dict(evidence: Evidence) -> dict:
    return {
        "source": evidence.source, "family": evidence.family,
        "kind": evidence.kind,
        "strength": _score_dict(evidence.strength) if evidence.strength else None,
        "detail": evidence.detail,
        "provenance": _provenance_dict(evidence.provenance),
    }


def _decision_dict(decision: Decision, source: SourceText) -> dict:
    return {
        "span": _span_dict(decision.span, source),
        "status": decision.status,
        "safe": _hypothesis_dict(decision.safe, source),
        "suggested": _hypothesis_dict(decision.suggested, source),
        "alternatives": [_hypothesis_dict(h, source)
                         for h in decision.alternatives],
        "reason": decision.reason,
        "reason_detail": decision.reason_detail,
        "evidence": [_evidence_dict(e) for e in decision.evidence],
        "provenance": _provenance_dict(decision.provenance),
    }


def _relation_dict(relation: RelationAssertion, source: SourceText) -> dict:
    return {
        "source_label": relation.source_label,
        "target_label": relation.target_label,
        "context": relation.context,
        "sense_id": relation.sense_id,
        "kind": relation.kind,
        "context_span": (_span_dict(relation.context_span, source)
                         if relation.context_span else None),
        "provenance": _provenance_dict(relation.provenance),
    }


def _transformation_dict(step: Transformation, source: SourceText) -> dict:
    return {
        "original_span": _span_dict(step.original_span, source),
        "replacement": step.replacement,
        "rule_id": step.rule_id,
        "reversible": step.reversible,
        "provenance": _provenance_dict(step.provenance),
    }


def _apply_extensions(node, path: str, extensions: dict) -> None:
    """Re-emit preserved unknown fields into the serialized tree."""
    if isinstance(node, dict):
        for key, value in list(node.items()):
            child = f"{path}.{key}" if path else key
            _apply_extensions(value, child, extensions)
        # Opaque keys can look like paths into the known tree. Never
        # recurse into an extension and merge unrelated fields into it.
        for key, canonical in extensions.get(path, ()):
            if key not in node:
                node[key] = json.loads(canonical)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            _apply_extensions(value, f"{path}[{index}]", extensions)


def dumps(payload: ContractPayload) -> str:
    """Serialize to canonical JSON text (the hashed form)."""
    _major(payload.contract_version)
    producer = {
        "name": payload.producer_name,
        "version": payload.producer_version,
        "config_fingerprint": payload.config_fingerprint,
    }
    _check_producer(producer)
    _validate_json(producer, "producer")
    source = payload.source
    for decision in payload.decisions:
        decision.validate(source)
    for relation in payload.relations:
        relation.validate(source)
    for step in payload.transformations:
        step.validate(source)
    envelope = {
        "contract_version": payload.contract_version,
        "producer": producer,
        "source": {
            "text": source.text,
            "sha256": source.sha256,
            "language": source.language,
        },
        "decisions": [_decision_dict(d, source) for d in payload.decisions],
        "relations": [_relation_dict(r, source) for r in payload.relations],
        "transformations": [_transformation_dict(t, source)
                            for t in payload.transformations],
    }
    if payload.extensions:
        _apply_extensions(envelope, "", payload.extension_map())
    return _canonical(envelope)


# --- Parsing ----------------------------------------------------------------

class _Parser:
    def __init__(self, source: SourceText):
        self.source = source
        self.extensions: dict[str, tuple[tuple[str, str], ...]] = {}

    def _fail(self, path: str, message: str):
        raise ContractFormatError(f"{path or '$'}: {message}")

    def _obj(self, value, path: str, known: frozenset) -> dict:
        if not isinstance(value, dict):
            self._fail(path, "expected object")
        unknown = {k: v for k, v in value.items() if k not in known}
        if unknown:
            self.extensions[path] = tuple(
                sorted((k, _canonical(v)) for k, v in unknown.items()))
        return value

    def _req(self, obj: dict, key: str, path: str):
        if key not in obj:
            self._fail(path, f"missing required field {key!r}")
        return obj[key]

    def _str(self, value, path: str) -> str:
        if type(value) is not str:
            self._fail(path, "expected string")
        return value

    def _opt_str(self, value, path: str):
        return None if value is None else self._str(value, path)

    def _int(self, value, path: str) -> int:
        if type(value) is not int:  # bool is not int here
            self._fail(path, "expected integer")
        return value

    def _bool(self, value, path: str) -> bool:
        if type(value) is not bool:
            self._fail(path, "expected boolean")
        return value

    def _list(self, value, path: str) -> list:
        if not isinstance(value, list):
            self._fail(path, "expected array")
        return value

    def _build(self, path: str, factory, *args, **kwargs):
        try:
            return factory(*args, **kwargs)
        except (ValueError, TypeError) as exc:
            self._fail(path, str(exc))

    def span(self, value, path: str) -> Span:
        obj = self._obj(value, path, frozenset(
            ("start", "end", "byte_start", "byte_end", "surface")))
        span = self._build(
            path, Span,
            self._int(self._req(obj, "start", path), f"{path}.start"),
            self._int(self._req(obj, "end", path), f"{path}.end"),
            self._int(self._req(obj, "byte_start", path), f"{path}.byte_start"),
            self._int(self._req(obj, "byte_end", path), f"{path}.byte_end"))
        try:
            span.validate(self.source)
        except ValueError as exc:
            self._fail(path, str(exc))
        if "surface" in obj:
            surface = self._str(obj["surface"], f"{path}.surface")
            if surface != self.source.text[span.start:span.end]:
                self._fail(f"{path}.surface",
                           "surface does not match source at span offsets")
        return span

    def score(self, value, path: str):
        if value is None:
            return None
        obj = self._obj(value, path,
                        frozenset(("value", "kind", "calibration_ref")))
        raw = self._req(obj, "value", path)
        number = self._build(f"{path}.value", _score_value, raw)
        return self._build(
            path, Score, number,
            self._str(self._req(obj, "kind", path), f"{path}.kind"),
            self._opt_str(obj.get("calibration_ref"),
                          f"{path}.calibration_ref"))

    def provenance(self, value, path: str) -> Provenance:
        if value is None:
            return Provenance()
        obj = self._obj(value, path, frozenset((
            "origin", "source_id", "source_sha256", "producer",
            "producer_version", "config_fingerprint")))
        return self._build(
            path, Provenance,
            origin=self._str(obj.get("origin", "derived"), f"{path}.origin"),
            source_id=self._str(obj.get("source_id", ""), f"{path}.source_id"),
            source_sha256=self._opt_str(obj.get("source_sha256"),
                                        f"{path}.source_sha256"),
            producer=self._str(obj.get("producer", ""), f"{path}.producer"),
            producer_version=self._str(obj.get("producer_version", ""),
                                       f"{path}.producer_version"),
            config_fingerprint=self._str(obj.get("config_fingerprint", ""),
                                         f"{path}.config_fingerprint"))

    def annotation(self, value, path: str) -> Annotation:
        obj = self._obj(value, path, frozenset(
            ("kind", "span", "label", "attributes", "provenance")))
        raw_attrs = obj.get("attributes", {})
        if not isinstance(raw_attrs, dict):
            self._fail(f"{path}.attributes", "expected object")
        attributes = tuple(sorted(raw_attrs.items()))
        return self._build(
            path, Annotation,
            kind=self._str(self._req(obj, "kind", path), f"{path}.kind"),
            span=self.span(self._req(obj, "span", path), f"{path}.span"),
            label=self._opt_str(obj.get("label"), f"{path}.label"),
            attributes=attributes,
            provenance=self.provenance(obj.get("provenance"),
                                       f"{path}.provenance"))

    def hypothesis(self, value, path: str) -> Hypothesis:
        obj = self._obj(value, path, frozenset(
            ("span", "annotations", "partition", "score", "rank")))
        annotations = tuple(
            self.annotation(item, f"{path}.annotations[{i}]")
            for i, item in enumerate(self._list(
                self._req(obj, "annotations", path), f"{path}.annotations")))
        hypothesis = self._build(
            path, Hypothesis,
            span=self.span(self._req(obj, "span", path), f"{path}.span"),
            annotations=annotations,
            partition=self._bool(self._req(obj, "partition", path),
                                 f"{path}.partition"),
            score=self.score(obj.get("score"), f"{path}.score"),
            rank=self._int(obj.get("rank", 0), f"{path}.rank"))
        try:
            hypothesis.validate(self.source)
        except ValueError as exc:
            self._fail(path, str(exc))
        return hypothesis

    def evidence(self, value, path: str) -> Evidence:
        obj = self._obj(value, path, frozenset((
            "source", "family", "kind", "strength", "detail", "provenance")))
        return self._build(
            path, Evidence,
            source=self._str(self._req(obj, "source", path), f"{path}.source"),
            family=self._str(self._req(obj, "family", path), f"{path}.family"),
            kind=self._str(self._req(obj, "kind", path), f"{path}.kind"),
            strength=self.score(obj.get("strength"), f"{path}.strength"),
            detail=self._str(obj.get("detail", ""), f"{path}.detail"),
            provenance=self.provenance(obj.get("provenance"),
                                       f"{path}.provenance"))

    def decision(self, value, path: str) -> Decision:
        obj = self._obj(value, path, frozenset((
            "span", "status", "safe", "suggested", "alternatives", "reason",
            "reason_detail", "evidence", "provenance")))
        decision = self._build(
            path, Decision,
            span=self.span(self._req(obj, "span", path), f"{path}.span"),
            status=self._str(self._req(obj, "status", path), f"{path}.status"),
            safe=self.hypothesis(self._req(obj, "safe", path), f"{path}.safe"),
            suggested=self.hypothesis(self._req(obj, "suggested", path),
                                      f"{path}.suggested"),
            alternatives=tuple(
                self.hypothesis(item, f"{path}.alternatives[{i}]")
                for i, item in enumerate(self._list(
                    obj.get("alternatives", []), f"{path}.alternatives"))),
            reason=self._str(obj.get("reason", "accepted"), f"{path}.reason"),
            reason_detail=self._str(obj.get("reason_detail", ""),
                                    f"{path}.reason_detail"),
            evidence=tuple(
                self.evidence(item, f"{path}.evidence[{i}]")
                for i, item in enumerate(self._list(
                    obj.get("evidence", []), f"{path}.evidence"))),
            provenance=self.provenance(obj.get("provenance"),
                                       f"{path}.provenance"))
        try:
            decision.validate(self.source)
        except ValueError as exc:
            self._fail(path, str(exc))
        return decision

    def relation(self, value, path: str) -> RelationAssertion:
        obj = self._obj(value, path, frozenset((
            "source_label", "target_label", "kind", "context_span",
            "context", "sense_id", "provenance")))
        context = obj.get("context_span")
        relation = self._build(
            path, RelationAssertion,
            source_label=self._str(self._req(obj, "source_label", path),
                                   f"{path}.source_label"),
            target_label=self._str(self._req(obj, "target_label", path),
                                   f"{path}.target_label"),
            kind=self._str(self._req(obj, "kind", path), f"{path}.kind"),
            context=self._opt_str(obj.get("context"), f"{path}.context"),
            sense_id=self._opt_str(obj.get("sense_id"), f"{path}.sense_id"),
            context_span=(self.span(context, f"{path}.context_span")
                          if context is not None else None),
            provenance=self.provenance(obj.get("provenance"),
                                       f"{path}.provenance"))
        relation.validate(self.source)
        return relation

    def transformation(self, value, path: str) -> Transformation:
        obj = self._obj(value, path, frozenset((
            "original_span", "replacement", "rule_id", "reversible",
            "provenance")))
        step = self._build(
            path, Transformation,
            original_span=self.span(self._req(obj, "original_span", path),
                                    f"{path}.original_span"),
            replacement=self._str(self._req(obj, "replacement", path),
                                  f"{path}.replacement"),
            rule_id=self._str(self._req(obj, "rule_id", path),
                              f"{path}.rule_id"),
            reversible=self._bool(self._req(obj, "reversible", path),
                                  f"{path}.reversible"),
            provenance=self.provenance(obj.get("provenance"),
                                       f"{path}.provenance"))
        step.validate(self.source)
        return step


def _major(version: str, path: str = "contract_version") -> int:
    if type(version) is not str:
        raise ContractFormatError(f"{path}: missing or not a string")
    parts = version.split(".")
    if len(parts) != 3 or not all(re.fullmatch(r"0|[1-9][0-9]*", p) for p in parts):
        raise ContractFormatError(
            f"{path}: expected semver 'MAJOR.MINOR.PATCH', got {version!r}")
    try:
        return int(parts[0])
    except ValueError as exc:
        raise ContractFormatError(f"{path}: invalid major version") from exc


def _check_producer(producer) -> None:
    if not isinstance(producer, dict):
        raise ContractFormatError("producer: expected object")
    for key in ("name", "version", "config_fingerprint"):
        if key in producer and type(producer[key]) is not str:
            raise ContractFormatError(f"producer.{key}: expected string")


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate object key {key!r}")
        result[key] = value
    return result


def _validate_json(value, path: str) -> None:
    """Check even opaque extensions can be emitted as canonical UTF-8."""
    if isinstance(value, dict):
        for key, item in value.items():
            _validate_json(key, path)
            _validate_json(item, f"{path}.{key}")
    elif isinstance(value, list):
        for i, item in enumerate(value):
            _validate_json(item, f"{path}[{i}]")
    elif isinstance(value, str):
        try:
            value.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise ContractFormatError(f"{path}: invalid Unicode") from exc
    elif isinstance(value, float) and not math.isfinite(value):
        raise ContractFormatError(f"{path}: nonfinite number")


def loads(text: str | bytes, *, accept_major: int | None = None,
          ) -> ContractPayload:
    """Parse and validate a contract payload.

    ``accept_major`` pins the contract major version the consumer accepts
    (default: this package's current major). A different major is
    rejected loudly rather than partially interpreted.
    """
    if isinstance(text, (bytes, bytearray)):
        try:
            text = bytes(text).decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise ContractFormatError("$: payload is not valid UTF-8") from exc
    if type(text) is not str:
        raise TypeError("payload must be str or bytes")
    try:
        envelope = json.loads(text, object_pairs_hook=_unique_object)
        _validate_json(envelope, "$")
    except RecursionError as exc:
        raise ContractFormatError("$: JSON nesting too deep") from exc
    except ContractFormatError:
        raise
    except ValueError as exc:
        raise ContractFormatError(f"$: invalid JSON: {exc}") from exc
    if not isinstance(envelope, dict):
        raise ContractFormatError("$: expected object envelope")

    version = envelope.get("contract_version")
    if accept_major is not None and (type(accept_major) is not int or accept_major < 0):
        raise ContractFormatError("accept_major: expected a nonnegative integer")
    accepted = _major(CONTRACT_VERSION) if accept_major is None else accept_major
    major = _major(version)
    if major != accepted:
        raise ContractFormatError(
            f"contract_version: major {major} not accepted "
            f"(consumer accepts major {accepted})")

    def fail(path, message):
        raise ContractFormatError(f"{path or '$'}: {message}")

    # Source first: span validation needs it.
    raw_source = envelope.get("source")
    if not isinstance(raw_source, dict):
        fail("source", "missing or not an object")
    if type(raw_source.get("text")) is not str:
        fail("source.text", "missing or not a string")
    if type(raw_source.get("sha256")) is not str or not raw_source["sha256"]:
        fail("source.sha256", "nonempty source digest required")
    try:
        source = SourceText(
            raw_source["text"],
            language=raw_source.get("language"),
            sha256=raw_source.get("sha256", ""))
    except (ValueError, TypeError) as exc:
        fail("source", str(exc))
    if raw_source.get("language") is not None \
            and type(raw_source.get("language")) is not str:
        fail("source.language", "expected string or null")

    parser = _Parser(source)
    parser._obj(envelope, "", frozenset((
        "contract_version", "producer", "source", "decisions", "relations",
        "transformations")))
    parser._obj(raw_source, "source",
                frozenset(("text", "sha256", "language")))

    producer = envelope.get("producer")
    _check_producer(producer)
    parser._obj(producer, "producer",
                frozenset(("name", "version", "config_fingerprint")))

    def items(key):
        value = envelope.get(key)
        if not isinstance(value, list):
            fail(key, "expected array")
        return value

    payload = ContractPayload(
        source=source,
        decisions=tuple(parser.decision(item, f"decisions[{i}]")
                        for i, item in enumerate(items("decisions"))),
        relations=tuple(parser.relation(item, f"relations[{i}]")
                        for i, item in enumerate(items("relations"))),
        transformations=tuple(
            parser.transformation(item, f"transformations[{i}]")
            for i, item in enumerate(items("transformations"))),
        producer_name=producer.get("name", ""),
        producer_version=producer.get("version", ""),
        config_fingerprint=producer.get("config_fingerprint", ""),
        contract_version=version,
        extensions=tuple(sorted(parser.extensions.items())),
    )
    return payload
