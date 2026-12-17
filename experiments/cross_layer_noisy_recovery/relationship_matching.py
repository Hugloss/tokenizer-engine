"""Nonblind diagnostic; candidate pair signatures are caller supplied."""
from .relationship_diagnostic import relationships
from .compound_features import word_spans
import unicodedata

def predict_relationship(source, labels, cues, fallback, *, bound=True):
    activities, objects = cues["activities"], cues["objects"]
    if bound:
        pairs = {(r.activity, r.object) for r in
                 relationships(source.text, activities, objects)}
    else:
        tokens = {unicodedata.normalize("NFC", source.text[a:b].casefold())
                  for a, b in word_spans(source.text)}
        pairs = {(activities[a], objects[b]) for a in tokens & activities.keys()
                 for b in tokens & objects.keys()}
    winners = [label for label, signatures in cues["candidate_pairs"].items()
               if label in labels and any(tuple(pair) in pairs for pair in signatures)]
    if len(winners) == 1:
        return winners[0]
    if winners:
        return None
    return fallback(source, labels)
