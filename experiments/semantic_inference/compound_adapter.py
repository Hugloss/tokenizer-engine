"""Experimental adapter: preserve hypotheses, not contextual truth."""
from dataclasses import dataclass
from tokenizer_engine.compound_snapshot import CompoundSnapshot, prepare_compound
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.sense_router import ContextDocument


@dataclass(frozen=True)
class MentionCompound:
    start: int
    end: int
    byte_start: int
    byte_end: int
    snapshot: CompoundSnapshot


def prepare_document_compounds(document, tokenizer):
    if not isinstance(document, ContextDocument):
        raise TypeError("expected ContextDocument")
    if not isinstance(tokenizer, CompoundTokenizer):
        raise TypeError("expected CompoundTokenizer")
    cache = {}
    result = []
    for span in document.words:
        document.require_mention(span)
        if document.text[span.start:span.end] != span.surface:
            raise ValueError("invalid original span")
        if span.surface not in cache:
            cache[span.surface] = prepare_compound(tokenizer, span.surface)
        result.append(MentionCompound(span.start, span.end,
                                      document.byte_offsets[span.start],
                                      document.byte_offsets[span.end],
                                      cache[span.surface]))
    return tuple(result)
