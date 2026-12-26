"""Technical identifier recognition and span protection (E6 v0).

Identifier-shaped strings in raw text -- part numbers, dimensions and
alphanumeric codes such as ``6205-2RS``, ``M12x1.5`` or ``SKF-6205`` --
must survive tokenization, normalization and fuzzy matching unchanged.
Until now that was caller responsibility only: ``word_spans`` splits on
``-``, ``.`` and ``/``, so ``6205-2RS`` became ``6205`` + ``2RS`` with
no typing or rejoining.

This module is deliberately conservative and heuristic. It recognizes
candidates that contain at least one digit together with a letter or
an internal separator, classifies them, and can partition text so
identifier spans are never split. It never rewrites the surface: the
exact surface is the identity, and ``search_key`` is an additional
lookup key, not a replacement. Ordinary Swedish prose, dates, times,
decimals and hyphenated words without digits are not identifiers.

Evidence status: authored fixtures only. No claim about identifier
recall on real catalogues; that needs admitted technical text.
"""
from __future__ import annotations

from dataclasses import dataclass
import re

from .contract import Annotation, SourceText, Span

IDENTIFIER_TYPES = frozenset(("part_number", "dimension", "alphanumeric_code"))

_CANDIDATE = re.compile(
    r"[A-Za-zÅÄÖåäö0-9]+(?:(?:[-./×]|(?<=\d),(?=\d))[A-Za-zÅÄÖåäö0-9]+)*")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_DECIMAL = re.compile(r"\d+[.,]\d+")
_UNIT = re.compile(
    r"\d+(?:[.,]\d+)?(?:mm|cm|km|kg|mg|ml|cl|dl|Hz|kHz|MHz|kW|MW|Nm|"
    r"bar|rpm|V|A|W|m|g|l|t)$")
_DIMENSION_X = re.compile(r"\d+(?:[.,]\d+)?[x×]\d+(?:[.,]\d+)?"
                          r"(?:[x×]\d+(?:[.,]\d+)?)?$")
_SEPARATOR = re.compile(r"[-./]")


@dataclass(frozen=True)
class IdentifierSpan:
    """One protected identifier occurrence, codepoint offsets."""

    start: int
    end: int
    surface: str
    identifier_type: str

    @property
    def search_key(self) -> str:
        """Lookup key only; the surface remains the identity."""
        return re.sub(r"[-./x×]", "", self.surface).upper()


@dataclass(frozen=True)
class TextSegment:
    """One piece of a partition; identifiers are never split."""

    start: int
    end: int
    surface: str
    identifier_type: str | None = None

    @property
    def is_identifier(self) -> bool:
        return self.identifier_type is not None


def _classify(surface: str) -> str | None:
    if not any(ch.isdigit() for ch in surface):
        return None
    if _DATE.fullmatch(surface) or _DECIMAL.fullmatch(surface):
        return None
    if surface.isdigit():
        return None
    has_letter = any(ch.isalpha() for ch in surface)
    if _UNIT.fullmatch(surface) or _DIMENSION_X.fullmatch(surface):
        return "dimension"
    if not has_letter:
        # Digit groups joined by separators without letters are dates,
        # times, ranges or decimals in ordinary text, not identifiers.
        return None
    if _SEPARATOR.search(surface) or "x" in surface[1:-1] or "×" in surface:
        # M12x1.5 style thread/dimension designations.
        if re.fullmatch(r"[A-Za-zÅÄÖåäö]\d+[x×]\d+(?:[.,]\d+)?", surface):
            return "dimension"
        return "part_number"
    return "alphanumeric_code"


def find_identifiers(text: str) -> tuple[IdentifierSpan, ...]:
    """All identifier spans in text, in order, never overlapping."""
    if type(text) is not str:
        raise TypeError("text must be a plain string")
    found = []
    for match in _CANDIDATE.finditer(text):
        surface = match.group()
        kind = _classify(surface)
        if "," in surface and kind != "dimension":
            # A comma may instead separate adjacent identifiers.
            for part in re.finditer(r"[^,]+", surface):
                part_kind = _classify(part.group())
                if part_kind:
                    found.append(IdentifierSpan(match.start() + part.start(),
                                                match.start() + part.end(),
                                                part.group(), part_kind))
        elif kind is not None:
            found.append(IdentifierSpan(match.start(), match.end(), surface, kind))
    return tuple(found)


def segment_preserving_identifiers(text: str) -> tuple[TextSegment, ...]:
    """Partition text exactly; identifier spans stay whole.

    Concatenating segment surfaces reproduces the input byte for byte
    (codepoint for codepoint); non-identifier text is left as maximal
    runs for downstream word/compound analysis.
    """
    segments = []
    cursor = 0
    for span in find_identifiers(text):
        if span.start > cursor:
            segments.append(TextSegment(cursor, span.start,
                                        text[cursor:span.start]))
        segments.append(TextSegment(span.start, span.end, span.surface,
                                    span.identifier_type))
        cursor = span.end
    if cursor < len(text):
        segments.append(TextSegment(cursor, len(text), text[cursor:]))
    return tuple(segments)


def identifier_annotations(source: SourceText) -> tuple[Annotation, ...]:
    """Contract annotations (kind ``identifier``) for a source text."""
    return tuple(
        Annotation(
            kind="identifier",
            span=Span.of(source, span.start, span.end),
            label=span.surface,
            attributes=(("identifier.type", span.identifier_type),),
        )
        for span in find_identifiers(source.text))
