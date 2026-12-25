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
from .identifiers import find_identifiers

_TOKEN = re.compile(r"[^\s]+")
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


def _classify(part: str, identifiers: set[tuple[int, int]],
              start: int, end: int) -> str:
    if (start, end) in identifiers or (
            any(c.isdigit() for c in part) and "-" in part):
        return "identifier"
    if _ABBREV.fullmatch(part):
        return "abbreviation"
    return "word"


def find_technical_compounds(
        text: str) -> tuple[TechnicalCompound, ...]:
    identifier_spans = {(s.start, s.end) for s in find_identifiers(text)}
    found = []
    for match in _TOKEN.finditer(text):
        token, start = match.group(0), match.start()
        while token and token[0] in "([{\"'":
            token, start = token[1:], start + 1
        end = start + len(token)
        while token and token[-1] in ".,;:!?)]}\"'":
            token, end = token[:-1], end - 1
        if "-" not in token or token.startswith("-") or token.endswith("-"):
            continue
        # Split on hyphens not inside an identifier span. Exception:
        # E6 over-claims 6205-2RS-lager as one part number; a trailing
        # lowercase Swedish word after a digit-bearing prefix is a
        # compound part, so that cut is allowed (documented overlap).
        def cut_allowed(i: int) -> bool:
            if not any(s <= start + i < e for s, e in identifier_spans):
                return True
            suffix = token[i + 1:]
            return (suffix.isalpha() and suffix.islower()
                    and len(suffix) >= 3
                    and any(c.isdigit() for c in token[:i]))

        cuts = [i for i, c in enumerate(token)
                if c == "-" and cut_allowed(i)]
        if not cuts:
            continue
        bounds = [0] + [c + 1 for c in cuts] + [len(token) + 1]
        parts = []
        for lo, hi in zip(bounds, bounds[1:]):
            surface = token[lo:hi - 1]
            if not surface:
                parts = []
                break
            parts.append(TechnicalPart(
                start + lo, start + hi - 1, surface,
                _classify(surface, identifier_spans,
                          start + lo, start + hi - 1)))
        if len(parts) < 2:
            continue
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
