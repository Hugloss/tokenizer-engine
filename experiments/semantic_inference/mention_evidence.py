"""Compose lexical and contextual evidence without selecting a meaning."""
from dataclasses import dataclass
from tokenizer_engine.context_features import PreparedMentionContext, prepare_mention_context
from compound_adapter import MentionCompound, prepare_document_compounds


@dataclass(frozen=True)
class MentionEvidence:
    lexical: MentionCompound
    context: PreparedMentionContext


def prepare_mention_evidence(document, tokenizer):
    lexical = prepare_document_compounds(document, tokenizer)
    result = []
    for span, item in zip(document.words, lexical, strict=True):
        context = prepare_mention_context(document, span)
        if (context.start, context.end, context.byte_start, context.byte_end) != (
                item.start, item.end, item.byte_start, item.byte_end):
            raise ValueError("lexical and contextual offsets disagree")
        if context.word != item.snapshot.word:
            raise ValueError("lexical and contextual surfaces disagree")
        result.append(MentionEvidence(item, context))
    return tuple(result)
