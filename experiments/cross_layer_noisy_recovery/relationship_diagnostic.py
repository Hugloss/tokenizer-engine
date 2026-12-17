"""Authored diagnostic: exact reviewed cue pairs, not grammatical parsing."""
import re
import unicodedata
from dataclasses import dataclass

@dataclass(frozen=True)
class Relationship:
    activity: str
    object: str
    clause: int
    activity_span: tuple[int, int]
    object_span: tuple[int, int]

def relationships(text, activities, objects):
    """Emit co-occurrences only within a clause without exclusion markers.

    Deliberately abstains on entire clauses with unresolved negation.
    Does not claim syntactic attachment or semantic identity.
    """
    result = []
    for index, clause in enumerate(re.finditer(r"[^.,;:!?]+", text)):
        tokens = list(re.finditer(r"[^\W_]+", clause.group()))
        normalized = [unicodedata.normalize("NFC", t.group().casefold()) for t in tokens]
        start = 0
        for end in range(len(tokens) + 1):
            if end != len(tokens) and normalized[end] != "men":
                continue
            segment = normalized[start:end]
            if not set(segment) & {"inte", "utan", "inga", "ingen", "inget", "saknar"}:
                for i in range(start, end):
                    if normalized[i] not in activities:
                        continue
                    for j in range(i + 1, end):
                        if normalized[j] in activities:
                            break  # do not bind across another reviewed activity
                        if normalized[j] not in objects:
                            continue
                        a, b = tokens[i], tokens[j]
                        result.append(Relationship(activities[normalized[i]], objects[normalized[j]],
                            index, (clause.start()+a.start(), clause.start()+a.end()),
                            (clause.start()+b.start(), clause.start()+b.end())))
            start = end + 1
    return tuple(result)
