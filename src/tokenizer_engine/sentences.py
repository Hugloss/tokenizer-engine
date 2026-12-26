"""Sentence boundary handling for Swedish text (F3 v0).

Until now nothing in ``src/`` segmented sentences: the contract
registered a ``sentence`` kind (A6) but no producer emitted it, so
consumers needing sentence spans split on ``.`` themselves and broke
on abbreviations (``t.ex.``), initials, decimals and identifiers.

This module is deliberately conservative and heuristic, in the same
style as ``identifiers`` (E6). It finds sentence spans with exact
codepoint offsets, never rewrites the surface, and defaults to
*no split*: a short record without terminal punctuation is one
sentence, and a period is only a boundary when the evidence is
strong. In particular a period does not split after a known Swedish
abbreviation, a single-letter initial, or between digits
(decimals, times, section numbers), and never inside a token
(URLs, e-mail addresses, part numbers such as ``M12x1.5``).

Known limits, stated rather than hidden:

- A known abbreviation is never treated as sentence-final, so
  ``... verktyg m.m. Nästa mening.`` stays one span. Resolving that
  needs gold boundary data, not a longer abbreviation list.
- Ellipsis and ``?!`` runs split only before an uppercase/digit
  continuation; before lowercase they are intra-sentence.
- A blank line is a boundary even without terminal punctuation
  (record/paragraph structure); a single newline is not.

Evidence status: authored fixtures only. No boundary-accuracy claim
on real Swedish text; that needs admitted gold data (plan F3 gate:
boundary accuracy on gold, offsets exact -- the offsets half is
property-tested here).
"""
from __future__ import annotations

from dataclasses import dataclass
import re

from .contract import Annotation, Provenance, SourceText, Span

# Swedish abbreviations whose final period is not a sentence boundary.
# Stored without the trailing period, lowercased, internal periods kept.
ABBREVIATIONS = frozenset((
    "bl.a", "ca", "dvs", "dr", "etc", "exkl", "fig", "fr.o.m", "inkl",
    "jfr", "kap", "kl", "m.fl", "m.m", "nr", "osv", "p.g.a", "prof",
    "resp", "s", "t.ex", "t.o.m", "ung", "vd",
))

_TERMINATORS = ".!?…"
_CLOSERS = "\"'”’»›)]}"
_OPENERS = "\"'“”‘«‹([{"
# Word (letters/digits/internal periods) immediately before a period.
_PRECEDING = re.compile(r"[^\W_]+(?:\.[^\W_]+)*")
BLANK_LINE = re.compile(r"\r?\n[^\S\r\n]*\r?\n")


@dataclass(frozen=True)
class SentenceSpan:
    """One sentence occurrence, codepoint offsets, surface exact."""

    start: int
    end: int
    surface: str
    terminator: str = ""  # terminal punctuation run, "" if none

    @property
    def content_end(self) -> int:
        """Absolute end before the terminator and any following closers."""
        if not self.terminator:
            return self.end
        end = self.end
        while end > self.start and self.surface[end - self.start - 1] in _CLOSERS:
            end -= 1
        return end - len(self.terminator)


def _is_boundary(text: str, start: int, end: int) -> bool:
    """Whether terminator run text[start:end] ends a sentence.

    ``end`` is just past the terminator run and any closing quotes or
    brackets. A boundary needs end-of-text or whitespace followed by
    an uppercase letter, a digit, or an opening quote/bracket before
    one of those; lowercase continuation is intra-sentence.
    """
    if end >= len(text):
        return True
    if not text[end].isspace():
        return False
    nxt = end
    while nxt < len(text) and text[nxt].isspace():
        nxt += 1
    # A paragraph break ends the sentence even before lowercase text.
    # Record the terminator here, before the blank-line fallback runs.
    if nxt >= len(text) or BLANK_LINE.search(text, end, nxt):
        return True
    ch = text[nxt]
    if ch in _OPENERS and nxt + 1 < len(text):
        ch = text[nxt + 1]
    return ch.isupper() or ch.isdigit()


def _period_is_abbreviation(text: str, dot: int) -> bool:
    # Only the immediately preceding token can be an abbreviation.
    start = dot
    while start and (text[start - 1].isalnum() or text[start - 1] == "."):
        start -= 1
    match = _PRECEDING.fullmatch(text, start, dot)
    if match is None:
        return False
    word = match.group()
    if word.lower() in ABBREVIATIONS:
        return True
    # Single-letter initial: "A. Svensson", also chained "A. B. Svensson".
    if len(word) == 1 and word.isalpha():
        return True
    return False


def find_sentences(text: str) -> tuple[SentenceSpan, ...]:
    """All sentence spans in text, in order, never overlapping.

    Spans are trimmed of surrounding whitespace; concatenating the
    surfaces with the whitespace gaps between them reproduces the
    input exactly. Empty or whitespace-only text yields no sentences.
    """
    if type(text) is not str:
        raise TypeError("text must be a plain string")
    spans: list[SentenceSpan] = []
    start = 0
    while start < len(text) and text[start].isspace():
        start += 1
    i = start
    while i < len(text):
        ch = text[i]
        if ch == "\n":
            blank = BLANK_LINE.match(text, i)
            if blank is not None and i > start:
                end = i
                while end > start and text[end - 1].isspace():
                    end -= 1
                if end > start:
                    spans.append(SentenceSpan(start, end, text[start:end]))
                start = blank.end()
                while start < len(text) and text[start].isspace():
                    start += 1
                i = start
                continue
            i += 1
            continue
        if ch not in _TERMINATORS:
            i += 1
            continue
        # Terminator run: "...", "?!", "!!", single "." etc.
        j = i
        while j < len(text) and text[j] in _TERMINATORS:
            j += 1
        run = text[i:j]
        end = j
        while end < len(text) and text[end] in _CLOSERS:
            end += 1
        if run == "." and (end >= len(text) or text[end].isspace()):
            prev = text[i - 1] if i > 0 else ""
            nxt = text[j] if j < len(text) else ""
            if prev.isdigit() and nxt.isdigit():
                i = j  # decimal, time or section number: 1.5, 12.30
                continue
            if _period_is_abbreviation(text, i):
                i = j
                continue
        if _is_boundary(text, i, end):
            spans.append(SentenceSpan(start, end, text[start:end], run))
            start = end
            while start < len(text) and text[start].isspace():
                start += 1
            i = start
        else:
            i = j
    if start < len(text):
        end = len(text)
        while end > start and text[end - 1].isspace():
            end -= 1
        if end > start:
            spans.append(SentenceSpan(start, end, text[start:end]))
    return tuple(spans)


def sentence_annotations(source: SourceText) -> tuple[Annotation, ...]:
    """Contract annotations (kind ``sentence``) for a source text."""
    provenance = Provenance(origin="heuristic", producer="tokenizer_engine.sentences")
    return tuple(
        Annotation(
            kind="sentence",
            span=Span.of(source, span.start, span.end),
            provenance=provenance,
        )
        for span in find_sentences(source.text))
