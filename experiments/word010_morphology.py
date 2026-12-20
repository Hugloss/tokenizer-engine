"""Candidate WORD010/SEM002: caller-supplied morphological evidence, no class codes."""
import re
from collections.abc import Mapping


def normalize_words(text: str, forms: Mapping[str, str]):
    """Return original spans and optional lemma; never guess unknown forms."""
    return tuple((m.start(), m.end(), m.group(), forms.get(m.group().casefold()))
                 for m in re.finditer(r"[^\W\d_]+", text))


def compound_heads(word: str, lexicon):
    """Return all suffix hypotheses, longest first, not a semantic decision."""
    folded = word.casefold()
    return tuple(sorted({head for head in lexicon if head and
                         len(head.casefold()) < len(folded) and
                         folded.endswith(head.casefold())},
                        key=lambda head: (-len(head.casefold()), head)))
