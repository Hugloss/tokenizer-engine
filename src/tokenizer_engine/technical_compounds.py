"""Technical compound + abbreviation analysis (E7), fixture level.

Hyphenated technical tokens (``CNC-fräsmaskin``, ``SKF-lager``,
``6205-2RS-lager``) are analysed as parts with exact spans: an
abbreviation/identifier prefix is preserved intact (E6), and the
Swedish remainder is exposed for compound analysis. Nothing is
rewritten and identifiers are never split internally. Boundary
accuracy on technical gold (B9/C2) remains the gate; this slice is
the span contract plus conservative part classification.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .contract import Annotation, Provenance, SourceText, Span
from .identifiers import _CANDIDATE, _classify as _identifier_type

_ABBREV = re.compile(r"[A-ZÅÄÖ]{2,}[0-9]*")


@dataclass(frozen=True)
class TechnicalPart:
    start: int
    end: int
    surface: str
    role: str  # abbreviation | identifier | word


@dataclass(frozen=True)
class TechnicalCompound:
    start: int
    end: int
    surface: str
    parts: tuple[TechnicalPart, ...]


def _classify(part: str) -> str:
    # The outer E6 match may include the Swedish suffix. Recheck the
    # isolated prefix so even short codes and dimensions keep their role.
    if _identifier_type(part) is not None:
        return "identifier"
    if _ABBREV.fullmatch(part):
        return "abbreviation"
    return "word"


def find_technical_compounds(
        text: str) -> tuple[TechnicalCompound, ...]:
    if type(text) is not str:
        raise TypeError("text must be a plain string")
    found = []
    # Use E6's exact token boundaries, including decimal commas. Punctuation
    # separating adjacent compounds must never appear inside either word.
    for match in _CANDIDATE.finditer(text):
        token = match.group()
        start, end = match.span()
        if "-" not in token:
            continue
        if _identifier_type(token) is not None:
            # Only expose a trailing lowercase word if the prefix is
            # itself an intact identifier, as in 6205-2RS-lager.
            prefix, _, suffix = token.rpartition("-")
            if not (suffix.isalpha() and suffix.islower() and len(suffix) >= 3
                    and _identifier_type(prefix) is not None):
                continue
            surfaces = [prefix, suffix]
        else:
            surfaces = token.split("-")
        parts = []
        cursor = start
        for surface in surfaces:
            parts.append(TechnicalPart(cursor, cursor + len(surface), surface,
                                       _classify(surface)))
            cursor += len(surface) + 1
        if not any(p.role in ("abbreviation", "identifier") for p in parts):
            continue  # ordinary hyphenated word, not technical
        found.append(TechnicalCompound(start, end, token, tuple(parts)))
    return tuple(found)


def technical_annotations(source: SourceText) -> tuple[Annotation, ...]:
    provenance = Provenance(
        origin="heuristic", producer="tokenizer_engine.technical_compounds")
    annotations = []
    for compound in find_technical_compounds(source.text):
        for part in compound.parts:
            annotations.append(Annotation(
                kind="compound.piece",
                span=Span.of(source, part.start, part.end),
                label=part.surface,
                attributes=(("edit", part.role),),
                provenance=provenance))
    return tuple(annotations)
