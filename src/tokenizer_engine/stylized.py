"""Stylized-text flagging (E8): evidence, never rewriting.

Detects tokens with digit/symbol substitutions inside letters
(``W3xthuset``, ``h4llå``, ``sk0g``) and flags them with a candidate
reading as provenance-carrying evidence. The original surface is
always preserved; nothing here normalizes, corrects or replaces text.
Conservative by design: identifiers (E6), pure numbers, dates and
ordinary words are never flagged, and a token needs at least two
letters with a substitution between or beside them.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .contract import Annotation, Provenance, SourceText, Span
from .identifiers import find_identifiers

_SUBSTITUTIONS = {"3": "e", "0": "o", "1": "i", "4": "a", "5": "s",
                  "7": "t", "@": "a", "$": "s"}
_TOKEN = re.compile(r"[^\s]+")
_LETTER = re.compile(r"[A-Za-zÅÄÖåäö]")


@dataclass(frozen=True)
class StylizedSpan:
    start: int
    end: int
    surface: str
    candidate_reading: str
    substitutions: tuple[tuple[str, str], ...]


def _candidate(token: str) -> tuple[str, tuple[tuple[str, str], ...]] | None:
    letters = [c for c in token if _LETTER.match(c)]
    if len(letters) < 2:
        return None
    subs = tuple((c, _SUBSTITUTIONS[c]) for c in token
                 if c in _SUBSTITUTIONS)
    if not subs:
        return None
    # Keep punctuation-separated numbers and email addresses out of
    # the substitution evidence.
    if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", token):
        return None
    if not any(c in _SUBSTITUTIONS and (
            (i and _LETTER.fullmatch(token[i - 1]))
            or (i + 1 < len(token) and _LETTER.fullmatch(token[i + 1])))
            for i, c in enumerate(token)):
        return None
    reading = "".join(_SUBSTITUTIONS.get(c, c) for c in token)
    return reading, subs


def find_stylized(text: str) -> tuple[StylizedSpan, ...]:
    # E6 identifiers win only when identifier-shaped: a separator or
    # digit-majority. A mostly-letter token with one substitution
    # (W3xthuset) is stylized text, not a part number, even though the
    # identifier recognizer also claims it; consumers get both flags
    # and decide. This overlap is recorded in docs/STYLIZED_TEXT.md.
    identifier_spans = {
        (s.start, s.end) for s in find_identifiers(text)
        if s.identifier_type == "dimension" or any(c in "-/." for c in s.surface)
        or sum(c.isdigit() for c in s.surface)
        >= sum(c.isalpha() for c in s.surface)}
    found = []
    for match in _TOKEN.finditer(text):
        token = match.group(0)
        start, end = match.start(), match.end()
        # Trim surrounding punctuation from the flagged span.
        while token and token[0] in "([{\"'":
            token, start = token[1:], start + 1
        while token and token[-1] in ".,;:!?)]}\"'":
            token, end = token[:-1], end - 1
        if not token or (start, end) in identifier_spans:
            continue
        if any(start < ie and is_ < end for is_, ie in identifier_spans):
            continue
        result = _candidate(token)
        if result is None:
            continue
        reading, subs = result
        found.append(StylizedSpan(start, end, token, reading, subs))
    return tuple(found)


def stylized_annotations(source: SourceText) -> tuple[Annotation, ...]:
    """Contract annotations; kind ``stylized`` is unregistered in
    contract 0.1.0 and therefore preserved-and-flagged per D4 until a
    minor registry addition."""
    provenance = Provenance(
        origin="heuristic", producer="tokenizer_engine.stylized")
    return tuple(
        Annotation(
            kind="stylized",
            span=Span.of(source, span.start, span.end),
            label=span.candidate_reading,
            attributes=(("substitutions",
                         ",".join(f"{a}>{b}" for a, b in span.substitutions)),),
            provenance=provenance)
        for span in find_stylized(source.text))
