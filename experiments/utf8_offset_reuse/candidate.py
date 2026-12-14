"""EXP038 source-only candidates for reusing validated UTF-8 bytes.

The public ContextDocument and public word_spans helpers are UNCHANGED here.
The frozen candidates differ only in redundant Unicode validation work.
"""
import hashlib
import re
from types import MappingProxyType

from tokenizer_engine.sense_fusion import TextSpan, word_spans
from tokenizer_engine.sense_router import ContextDocument, _utf8


def _byte_lead_offsets(valid_raw: bytes) -> tuple[int, ...]:
    """Offsets of UTF-8 leading bytes, plus final endpoint.

    valid_raw MUST have been produced by strict source encoding; only that
    precondition makes noncontinuation bytes correspond to exact codepoints.
    This is deliberately experiment-internal, not a public unvalidated API.
    """
    return tuple(i for i, b in enumerate(valid_raw) if b & 0xC0 != 0x80) + (
        len(valid_raw),
    )


def _document(text: str, raw: bytes, words: tuple[TextSpan, ...],
              offsets: tuple[int, ...]) -> ContextDocument:
    surfaces: dict[str, list[TextSpan]] = {}
    for span in words:
        surfaces.setdefault(span.surface.casefold(), []).append(span)
    return ContextDocument(
        text, hashlib.sha256(raw).hexdigest(),
        words, offsets,
        MappingProxyType({span.start:i for i,span in enumerate(words)}),
        MappingProxyType({key:tuple(items)
                          for key,items in surfaces.items()}),
    )


def from_valid_utf8_leads(text: str) -> ContextDocument:
    """B: scan validated raw bytes for byte offsets; preserve word_spans()."""
    raw = _utf8(text)
    offsets = _byte_lead_offsets(raw)
    words = word_spans(text)
    return _document(text, raw, words, offsets)


def from_single_validation(text: str) -> ContextDocument:
    """C: reuse raw for offsets and the successful UTF-8 validation."""
    raw = _utf8(text)
    offsets = _byte_lead_offsets(raw)
    words = tuple(TextSpan(m.start(),m.end(),m.group())
                  for m in re.finditer(r"\w+",text,flags=re.UNICODE))
    return _document(text, raw, words, offsets)
