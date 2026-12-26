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

from .contract import Annotation, Provenance, SourceText, Span, fingerprint_config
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
    pattern = re.compile(r"(?<!\w)(?=(" + re.escape(surface) + r")(?!\w))",
                         re.IGNORECASE)
    found = []
    for sentence in find_sentences(text):
        for match in pattern.finditer(text, sentence.start, sentence.end):
            found.append(Occurrence(
                index=len(found), start=match.start(1), end=match.end(1),
                surface=match.group(1),
                sentence_start=sentence.start, sentence_end=sentence.end))
    return tuple(found)


def occurrence_annotations(source: SourceText,
                           surface: str) -> tuple[Annotation, ...]:
    occurrences = find_occurrences(source.text, surface)
    provenance = Provenance(
        origin="derived", producer="tokenizer_engine.occurrences",
        config_fingerprint=fingerprint_config({"surface": surface}))
    return tuple(
        Annotation(kind="sense.mention",
                   span=Span.of(source, occurrence.start, occurrence.end),
                   label=occurrence.surface, provenance=provenance)
        for occurrence in occurrences)
