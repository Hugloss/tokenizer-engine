"""Negation scope features (F2): cue + scope spans as evidence.

Feature only -- no classification claim, no polarity decision for a
consumer. Swedish cues (inte, ej, aldrig, ingen/inget/inga, knappast)
are flagged with a scope span running to the end of the containing
clause (sentence end or a clause boundary: comma/semicolon before a
conjunction, or ``men``/``utan`` contrast). Scope heuristics are
conservative and labelled as such; scope accuracy on gold is the F2
gate and remains open. ``utan`` is deliberately not a cue: it is
usually a preposition/conjunction, and flagging it would invert
ordinary text.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .contract import Annotation, Provenance, SourceText, Span
from .sentences import find_sentences

CUES = frozenset((
    "inte", "ej", "aldrig", "ingen", "inget", "inga", "knappast",
    "icke",
))
_WORD = re.compile(r"\w+")
_CLAUSE_BREAK = re.compile(
    r"[,;]\s*(?:och|men|utan|eller|samt)\b|\s+(?:men|utan)\b", re.IGNORECASE)


@dataclass(frozen=True)
class Negation:
    cue_start: int
    cue_end: int
    cue: str
    scope_start: int
    scope_end: int

    def scope_surface(self, text: str) -> str:
        return text[self.scope_start:self.scope_end]


def find_negations(text: str) -> tuple[Negation, ...]:
    sentences = find_sentences(text)
    found = []
    for match in _WORD.finditer(text):
        if match.group(0).casefold() not in CUES:
            continue
        sentence = next(
            (s for s in sentences if s.start <= match.start() < s.end),
            None)
        scope_end = sentence.end if sentence else len(text)
        tail = text[match.end():scope_end]
        break_match = _CLAUSE_BREAK.search(tail)
        if break_match:
            scope_end = match.end() + break_match.start()
        # Trim trailing terminal punctuation/space from scope.
        while scope_end > match.end() and text[scope_end - 1] in " .!?;:":
            scope_end -= 1
        found.append(Negation(
            cue_start=match.start(), cue_end=match.end(),
            cue=match.group(0), scope_start=match.start(),
            scope_end=scope_end))
    return tuple(found)


def negation_annotations(source: SourceText) -> tuple[Annotation, ...]:
    provenance = Provenance(
        origin="heuristic", producer="tokenizer_engine.negation")
    annotations = []
    for negation in find_negations(source.text):
        annotations.append(Annotation(
            kind="negation.cue",
            span=Span.of(source, negation.cue_start, negation.cue_end),
            label=negation.cue, provenance=provenance))
        annotations.append(Annotation(
            kind="negation.scope",
            span=Span.of(source, negation.scope_start, negation.scope_end),
            provenance=provenance))
    return tuple(annotations)
