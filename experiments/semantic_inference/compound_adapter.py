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


def selected_spans(document, mentions=None):
    if not isinstance(document, ContextDocument):
        raise TypeError("expected ContextDocument")
    spans = document.words if mentions is None else tuple(mentions)
    indices = tuple(document.require_mention(span) for span in spans)
    if len(set(indices)) != len(indices):
        raise ValueError("duplicate mention")
    return spans


def prepare_document_compounds(document, tokenizer, *, mentions=None):
    if not isinstance(document, ContextDocument):
        raise TypeError("expected ContextDocument")
    if not isinstance(tokenizer, CompoundTokenizer):
        raise TypeError("expected CompoundTokenizer")
    cache = {}
    result = []
    for span in selected_spans(document, mentions):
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
