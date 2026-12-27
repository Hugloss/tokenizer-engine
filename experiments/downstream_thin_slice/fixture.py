"""Frozen authored fixture for the G2 thin slice.

Heads carry the gold category; modifiers carry none. Test
compounds are novel combinations of seen constituents.
"""
import itertools

HEADS = {
    "hus": "place", "gata": "place", "väg": "place", "skog": "place",
    "bok": "object", "bil": "object", "dörr": "object",
    "man": "person", "kvinna": "person",
}
MODIFIERS = ("järn", "sol", "stora", "gamla", "nya", "röda")

# (surface, gold category); linker -s- after consonant-final stems.
def _surface(modifier, head):
    return modifier + ("s" if modifier[-1] not in "aeiouåäö" else "") + head


COMPOUNDS = tuple(
    (_surface(m, h), HEADS[h])
    for m, h in itertools.product(MODIFIERS, HEADS)
)

# Hold out every 5th combination (surface-disjoint from training).
TEST = tuple(c for i, c in enumerate(COMPOUNDS) if i % 5 == 4)
TRAIN = tuple(c for i, c in enumerate(COMPOUNDS) if i % 5 != 4)

LEXICON = {stem: 10 for stem in set(HEADS) | set(MODIFIERS)}
