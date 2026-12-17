"""Conservative authored-pilot polarity heuristic, not a Swedish parser."""
import re
from dataclasses import dataclass

@dataclass(frozen=True)
class ScopedToken:
    surface: str
    start: int
    end: int
    excluded: bool

def scoped_tokens(text):
    excluded = False
    result = []
    matches = tuple(re.finditer(r"[^\W_]+|[.,;:!?]", text))
    for i, match in enumerate(matches):
        surface = match.group()
        word = surface.casefold()
        if word in (".", ",", ";", ":", "!", "?", "men"):
            excluded = False
        elif word == "inte" and i + 1 < len(matches) and matches[i + 1].group().casefold() == "bara":
            # "inte bara" is not ordinary exclusion.
            continue
        elif word in ("inte", "utan", "inga", "ingen", "inget"):
            excluded = True
        else:
            result.append(ScopedToken(surface, match.start(), match.end(), excluded))
    return tuple(result)

def positive_text(text):
    """Mask excluded spans, preserving character positions; not byte offsets."""
    keep = [False] * len(text)
    for token in scoped_tokens(text):
        if not token.excluded:
            keep[token.start:token.end] = [True] * (token.end-token.start)
    return "".join(char if allowed else " " for char, allowed in zip(text, keep))
