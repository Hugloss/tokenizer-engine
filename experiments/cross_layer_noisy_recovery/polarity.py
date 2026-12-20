"""Conservative authored-pilot polarity heuristic, not a Swedish parser."""
from dataclasses import dataclass
from .spans import cue_key, word_spans

@dataclass(frozen=True)
class ScopedToken:
    surface: str
    start: int
    end: int
    excluded: bool

def scoped_tokens(text):
    excluded = False
    additive = False
    result = []
    spans = list(word_spans(text, punctuation=".,;:!?"))
    keys = [cue_key(text[a:b]) for a, b in spans]
    for i, (start, end) in enumerate(spans):
        word = keys[i]
        following = keys[i + 1] if i + 1 < len(keys) else None
        if word in (".", ",", ";", ":", "!", "?", "men"):
            excluded = False
            if word != ",":
                additive = False
        elif word == "inte" and following == "bara":
            # "inte bara" is not ordinary exclusion.
            additive = not excluded
            continue
        elif word == "utan" and additive and following in ("även", "också"):
            additive = False
            excluded = False
        elif word == "utan" and following == "tvekan":
            continue
        elif word in ("inte", "utan", "inga", "ingen", "inget"):
            excluded = True
            additive = False
        else:
            result.append(ScopedToken(text[start:end], start, end, excluded))
    return tuple(result)

def positive_text(text):
    """Mask excluded spans, preserving character positions; not byte offsets."""
    keep = [False] * len(text)
    for token in scoped_tokens(text):
        if not token.excluded:
            keep[token.start:token.end] = [True] * (token.end-token.start)
    return "".join(char if allowed else " " for char, allowed in zip(text, keep))
