"""Conservative misspelling correction over spelling-variant evidence.

Correction is abstention by default: a word is rewritten only when
the caller-owned :class:`SpellingVariantIndex` returns a *trusted*
form (exact, unique normalized, or unique reviewed alias). Heuristic
candidates alone never authorize a rewrite, and identifier spans
in text are never touched. The original bytes are preserved when
no correction is made.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from .identifiers import find_identifiers
from .spelling_variants import SpellingVariantIndex

_URL = re.compile(r"(?:[a-z][a-z0-9+.-]*://|www\.)", re.I)


def _protected(text: str):
    """Protect whole whitespace tokens containing addresses, plus technical spans."""
    spans = [(s.start, s.end) for s in find_identifiers(text)]
    for match in re.finditer(r"\S+", text):
        token = match.group()
        if "@" in token or _URL.match(token.lstrip("([{<\"'")):
            spans.append(match.span())
    merged = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    return merged


@dataclass(frozen=True)
class Correction:
    original: str
    corrected: str
    changed: bool
    reason: str  # 'exact' | 'normalized_exact' | 'reviewed_alias' | 'abstain'


def correct_word(index: SpellingVariantIndex, word: str) -> Correction:
    """Correct one word, or abstain. Never rewrites heuristic-only hits."""
    if len(word) > index.max_token_chars or _protected(word):
        return Correction(word, word, False, "abstain")
    lookup = index.lookup(word)
    if lookup.trusted_form is not None and lookup.trusted_form != word:
        return Correction(word, lookup.trusted_form, True, lookup.reason)
    if lookup.trusted_form == word:
        return Correction(word, word, False, "exact")
    return Correction(word, word, False, "abstain")


def correct_text(index: SpellingVariantIndex, text: str) -> str:
    """Correct non-identifier words in text; identifier spans are copied
    verbatim and every other byte is preserved unless a word is
    corrected under the trusted-form guard."""
    def prose(chunk):
        start = 0
        for i, char in enumerate(chunk):
            if char.isalnum() or char == "_" or unicodedata.category(char).startswith("M"):
                continue
            if i > start:
                yield correct_word(index, chunk[start:i]).corrected
            yield char
            start = i + 1
        if start < len(chunk):
            yield correct_word(index, chunk[start:]).corrected

    out = []
    cursor = 0
    for start, end in _protected(text):
        out.extend(prose(text[cursor:start]))
        out.append(text[start:end])
        cursor = end
    out.extend(prose(text[cursor:]))
    return "".join(out)
