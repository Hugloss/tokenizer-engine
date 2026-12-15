"""One exact, horizontal-only source separator for reviewed lexical evidence.

The input is an original between-word Unicode slice, never a normalized
rendering. This helper does not decide meaning, segmentation or punctuation.
"""

from __future__ import annotations

import unicodedata


def horizontal_word_gap(gap: str) -> bool:
    """Accept only nonempty horizontal word gaps: HTAB or Unicode Zs spaces.

    Never cross a newline, Unicode line/paragraph separator, vertical control,
    punctuation or an empty source span. Match by character category; Unicode
    normalization or line-splitting can change exact source coordinates.
    """
    if type(gap) is not str:
        raise TypeError("original word gap must be a plain string")
    return bool(gap) and all(
        char in (" ", "\t") or unicodedata.category(char) == "Zs"
        for char in gap
    )
