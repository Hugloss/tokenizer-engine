"""Segmentation primitives (F5): candidate boundaries + uncertainty.

Reversible by construction: boundaries are offsets into the exact
source, segments partition it exactly, and joining segments with
their separators reproduces the input byte for byte. Short records
default to no-split -- a company description of one or two sentences
is one segment unless the caller explicitly lowers the threshold.
Strengths are labelled heuristic strengths, never probabilities;
split/no-split accuracy on gold is the F5 gate and remains open.
Chunking policy (whether to use segments at all) is the consumer's
decision (F6), not claimed here.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .contract import Annotation, Provenance, SourceText, Span, fingerprint_config
from .sentences import BLANK_LINE, find_sentences

BOUNDARY_KINDS = frozenset(("paragraph", "sentence", "line"))


def _check_strength(value: float) -> None:
    if type(value) not in (int, float) or not 0 <= value <= 1:
        raise ValueError("strength must be a number in [0, 1]")


@dataclass(frozen=True)
class Boundary:
    """A candidate split point: segment ends at ``offset``."""

    offset: int
    kind: str
    strength: float  # heuristic_strength in [0, 1], not a probability

    def __post_init__(self) -> None:
        if type(self.offset) is not int or self.offset < 0:
            raise ValueError("offset must be a nonnegative integer")
        if self.kind not in BOUNDARY_KINDS:
            raise ValueError(f"unknown boundary kind {self.kind!r}")
        _check_strength(self.strength)


@dataclass(frozen=True)
class Segmentation:
    text: str
    boundaries: tuple[Boundary, ...]
    segments: tuple[tuple[int, int], ...]  # (start, end) codepoint spans

    def round_trip(self) -> str:
        return "".join(self.text[start:end] for start, end in self.segments)


def candidate_boundaries(text: str) -> tuple[Boundary, ...]:
    """All candidate boundaries, strongest evidence per offset."""
    sentences = find_sentences(text)
    best = {span.end: Boundary(span.end, "sentence", 0.8)
            for span in sentences[:-1]}
    # A line break can occur inside an F3 sentence. Treat the whole
    # whitespace gap as one separator, leaving its bytes in the next span.
    for gap in re.finditer(r"\s+", text):
        offset = gap.start()
        if not offset or gap.end() == len(text) or "\n" not in gap.group():
            continue
        if BLANK_LINE.search(gap.group()):
            best[offset] = Boundary(offset, "paragraph", 0.95)
        else:
            best.setdefault(offset, Boundary(offset, "line", 0.6))
    return tuple(best[offset] for offset in sorted(best))


def segment(text: str, *, min_chars: int = 280,
            min_strength: float = 0.75) -> Segmentation:
    """Partition ``text`` at boundaries meeting the strength floor.

    Records shorter than ``min_chars`` are never split (default
    no-split for short records); pass ``min_chars=0`` to opt out.
    """
    if type(text) is not str:
        raise TypeError("text must be a plain string")
    if type(min_chars) is not int or min_chars < 0:
        raise ValueError("min_chars must be a nonnegative integer")
    _check_strength(min_strength)
    if not text:
        return Segmentation(text, (), ())
    if len(text) < min_chars:
        return Segmentation(text, (), ((0, len(text)),))
    chosen = tuple(b for b in candidate_boundaries(text)
                   if b.strength >= min_strength
                   and 0 < b.offset < len(text))
    points = [0] + [b.offset for b in chosen] + [len(text)]
    segments = tuple(zip(points, points[1:]))
    return Segmentation(text, chosen, segments)


def segment_annotations(source: SourceText, *,
                        min_chars: int = 280,
                        min_strength: float = 0.75) -> tuple[Annotation, ...]:
    result = segment(source.text, min_chars=min_chars, min_strength=min_strength)
    provenance = Provenance(
        origin="heuristic", producer="tokenizer_engine.segmentation",
        config_fingerprint=fingerprint_config(
            {"min_chars": min_chars, "min_strength": float(min_strength)}))
    # Kind "segment" is unregistered in contract 0.1.0 (preserved and
    # flagged per D4); "sentence" allows no attributes and a segment
    # may contain several sentences, so reusing it would mislabel.
    return tuple(
        Annotation(kind="segment",
                   span=Span.of(source, start, end),
                   attributes=(("index", index),),
                   provenance=provenance)
        for index, (start, end) in enumerate(result.segments))
