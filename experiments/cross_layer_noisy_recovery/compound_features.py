"""Pilot adapter to existing reversible compound analysis; no gold inputs."""
import re
from dataclasses import dataclass
from tokenizer_engine.compounds import CompoundTokenizer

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

def compound_evidence(source, splitter: CompoundTokenizer):
    """Retain competing heads as alternatives, never as independent votes."""
    result = []
    byte_offsets = [0]
    for char in source.text:
        byte_offsets.append(byte_offsets[-1] + len(char.encode("utf-8")))
    cache = {}
    for match in re.finditer(r"[^\W_]+", source.text):
        surface = match.group()
        # Avoid pretending casefolded offsets are original offsets.
        word = surface.lower()
        if len(word) != len(surface) or len(word) > splitter.max_word_length:
            continue
        if word not in cache:
            cache[word] = splitter.analyze(word, top_k=16)
        analyses = cache[word]
        compounds = [a for a in analyses if a.is_compound]
        if not compounds:
            continue
        heads = tuple(sorted({a.pieces[-1].lexeme for a in compounds}))
        components = tuple(sorted({p.lexeme for a in compounds for p in a.pieces}))
        alternatives = tuple(sorted({tuple(p.lexeme for p in a.pieces)
                                     for a in compounds}))
        whole = any(a.status == "recognized" and len(a.pieces) == 1
                    for a in analyses)
        result.append(CompoundEvidence(surface, match.start(), match.end(),
                                       heads, components, alternatives, whole,
                                       len(analyses) == 16,
                                       byte_offsets[match.start()],
                                       byte_offsets[match.end()]))
    return tuple(result)
