"""EXP039 source-only candidate: UTF-8 widths from already validated scalars.

Keep the original ContextDocument.from_text and EXP038 algorithms unchanged.
This isolates ordinal offset arithmetic: the original word_spans() call
still performs the same independent strict text validation.
"""
import hashlib
from types import MappingProxyType

from tokenizer_engine.sense_fusion import word_spans
from tokenizer_engine.sense_router import ContextDocument, _utf8


def from_ordinal_widths(text: str) -> ContextDocument:
    """Return a fully source-identical ContextDocument using ordinal widths.

    UTF-8 strict validation is FIRST: lone surrogates must never pass.
    The local cursor avoids querying the previous offset on every scalar.
    No normalization, lost original surface, or altered regular expression.
    """
    raw = _utf8(text)
    offsets = [0]
    byte_pos = 0
    for char in text:
        cp = ord(char)
        byte_pos += 1 if cp < 128 else 2 if cp < 2048 else 3 if cp < 65536 else 4
        offsets.append(byte_pos)
    words = word_spans(text)
    by_surface: dict[str, list] = {}
    for span in words:
        by_surface.setdefault(span.surface.casefold(), []).append(span)
    return ContextDocument(
        text, hashlib.sha256(raw).hexdigest(), words, tuple(offsets),
        MappingProxyType({span.start: i for i, span in enumerate(words)}),
        MappingProxyType({key: tuple(value) for key, value in by_surface.items()}),
    )
