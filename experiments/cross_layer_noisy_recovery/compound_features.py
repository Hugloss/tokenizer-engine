"""Pilot adapter to existing reversible compound analysis; no gold inputs."""
import unicodedata
from dataclasses import dataclass
from tokenizer_engine.compounds import CompoundTokenizer
from .inflection import HeadHypothesis, supported_hypotheses

@dataclass(frozen=True)
class CompoundEvidence:
    surface: str
    start: int
    end: int
    heads: tuple[str, ...]
    components: tuple[str, ...]
    alternatives: tuple[tuple[str, ...], ...]
    whole_word_present: bool
    ranking_at_capacity: bool
    byte_start: int
    byte_end: int
    inflections: tuple[HeadHypothesis, ...] = ()

def word_spans(text):
    """Keep combining marks attached to the preceding alphanumeric token."""
    start = None
    for i, char in enumerate(text):
        if char.isalnum() or (start is not None and unicodedata.category(char).startswith("M")):
            if start is None:
                start = i
        elif start is not None:
            yield start, i
            start = None
    if start is not None:
        yield start, len(text)

def compound_evidence(source, splitter: CompoundTokenizer, *, head_forms=None):
    """Retain competing heads as alternatives, never as independent votes."""
    result = []
    byte_offsets = [0]
    for char in source.text:
        byte_offsets.append(byte_offsets[-1] + len(char.encode("utf-8")))
    cache = {}
    inflection_cache = {}
    for start, end in word_spans(source.text):
        surface = source.text[start:end]
        # Only occurrence offsets refer to original text; internal normalized
        # component boundaries are deliberately not exposed.
        word = unicodedata.normalize("NFC", surface.lower())
        if len(word) > splitter.max_word_length:
            continue
        if word not in cache:
            cache[word] = splitter.analyze(word, top_k=16)
        analyses = cache[word]
        compounds = [a for a in analyses if a.is_compound]
        if head_forms is not None and word.isalpha():
            if word not in inflection_cache:
                inflection_cache[word] = supported_hypotheses(word, head_forms, splitter)
            inflections = inflection_cache[word]
        else:
            inflections = ()
        if not compounds and not inflections:
            continue
        heads = tuple(sorted({a.pieces[-1].lexeme for a in compounds}))
        components = tuple(sorted({p.lexeme for a in compounds for p in a.pieces}))
        alternatives = tuple(sorted({tuple(p.lexeme for p in a.pieces)
                                     for a in compounds}))
        whole = any(a.status == "recognized" and len(a.pieces) == 1
                    for a in analyses)
        result.append(CompoundEvidence(surface, start, end,
                                       heads, components, alternatives, whole,
                                       len(analyses) == 16,
                                       byte_offsets[start],
                                       byte_offsets[end], inflections))
    return tuple(result)
