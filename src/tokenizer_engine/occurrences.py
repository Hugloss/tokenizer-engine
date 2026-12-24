"""Multiple target occurrences (D7, SEM004-F11): per-occurrence spans.

Each occurrence of a target surface is an independent mention with
its own exact span and local context window. Nothing is shared or
merged across occurrences: a sense decision for occurrence 1 must
never leak into occurrence 2, which may carry a different sense
(``banken`` the bank vs ``banken`` the bench in one text). This is
the fixture-level contract D6/D8 ranking must respect; per-occurrence
gold accuracy remains open (D5 audit: SweWiC pairs do not provide it).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .contract import Annotation, Provenance, SourceText, Span
from .sentences import find_sentences


@dataclass(frozen=True)
class Occurrence:
    index: int
    start: int
    end: int
    surface: str
    sentence_start: int
    sentence_end: int

    def context(self, text: str) -> str:
        return text[self.sentence_start:self.sentence_end]


def find_occurrences(text: str, surface: str) -> tuple[Occurrence, ...]:
    if type(surface) is not str or not surface.strip():
        raise ValueError("surface must be a nonempty string")
    pattern = re.compile(r"(?<!\w)" + re.escape(surface) + r"(?!\w)",
                         re.IGNORECASE)
    sentences = find_sentences(text)
    found = []
    for match in pattern.finditer(text):
        sentence = next(
            (s for s in sentences if s.start <= match.start() < s.end),
            None)
        found.append(Occurrence(
            index=len(found), start=match.start(), end=match.end(),
            surface=match.group(0),
            sentence_start=sentence.start if sentence else 0,
            sentence_end=sentence.end if sentence else len(text)))
    return tuple(found)


def occurrence_annotations(source: SourceText,
                           surface: str) -> tuple[Annotation, ...]:
    provenance = Provenance(
        origin="derived", producer="tokenizer_engine.occurrences")
    return tuple(
        Annotation(kind="sense.mention",
                   span=Span.of(source, occurrence.start, occurrence.end),
                   label=occurrence.surface, provenance=provenance)
        for occurrence in find_occurrences(source.text, surface))
