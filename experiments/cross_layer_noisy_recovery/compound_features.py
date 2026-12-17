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

def compound_evidence(source, splitter: CompoundTokenizer):
    """Retain competing heads as alternatives, never as independent votes."""
    result = []
    for match in re.finditer(r"[^\W_]+", source.text):
        surface = match.group()
        # Avoid pretending casefolded offsets are original offsets.
        word = surface.lower()
        if len(word) != len(surface) or len(word) > splitter.max_word_length:
            continue
        analyses = splitter.analyze(word, top_k=16)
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
                                       heads, components, alternatives, whole))
    return tuple(result)
