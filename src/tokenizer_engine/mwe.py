"""Multi-word expression recognition (F1) from a caller lexicon.

Caller-supplied phrases only; no bundled MWE list, no discovery, no
precision/recall claim without admitted gold (B10). Matches are a
layer, not a partition: overlapping candidates are all reported with
their phrase identity, and ``longest_non_overlapping`` is an explicit
consumer-side selection, never silently applied. Matching is
case-insensitive on word boundaries; surface and offsets are exact.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

from .contract import Annotation, Provenance, SourceText, Span


@dataclass(frozen=True)
class MweMatch:
    start: int
    end: int
    surface: str
    phrase: str  # caller lexicon entry, as supplied


class MweIndex:
    def __init__(self, phrases: Iterable[str]) -> None:
        cleaned = []
        for phrase in phrases:
            if type(phrase) is not str or len(phrase.split()) < 2:
                raise ValueError("MWE phrases need at least two words")
            cleaned.append(phrase)
        if not cleaned:
            raise ValueError("empty MWE lexicon")
        self._phrases = tuple(cleaned)
        alternatives = sorted(
            (re.escape(p) for p in cleaned), key=len, reverse=True)
        self._pattern = re.compile(
            r"(?<!\w)(?:" + "|".join(alternatives) + r")(?!\w)",
            re.IGNORECASE)

    def find(self, text: str) -> tuple[MweMatch, ...]:
        """All matches including overlaps (layer semantics)."""
        found = []
        for phrase in self._phrases:
            pattern = re.compile(
                r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", re.IGNORECASE)
            for match in pattern.finditer(text):
                found.append(MweMatch(match.start(), match.end(),
                                      match.group(0), phrase))
        found.sort(key=lambda m: (m.start, -(m.end - m.start)))
        return tuple(found)


def longest_non_overlapping(
        matches: tuple[MweMatch, ...]) -> tuple[MweMatch, ...]:
    """Greedy longest-first selection; explicit consumer choice."""
    chosen: list[MweMatch] = []
    for match in sorted(matches, key=lambda m: (-(m.end - m.start), m.start)):
        if any(match.start < c.end and c.start < match.end for c in chosen):
            continue
        chosen.append(match)
    return tuple(sorted(chosen, key=lambda m: m.start))


def mwe_annotations(source: SourceText,
                    index: MweIndex) -> tuple[Annotation, ...]:
    provenance = Provenance(
        origin="caller_supplied", producer="tokenizer_engine.mwe")
    return tuple(
        Annotation(kind="mwe",
                   span=Span.of(source, match.start, match.end),
                   label=match.phrase, provenance=provenance)
        for match in index.find(source.text))
