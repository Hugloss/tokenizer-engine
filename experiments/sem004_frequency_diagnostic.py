"""SEM004-C: frequency ranking of distinct packed-forest head candidates."""
from math import isfinite
from sem004_packed_diagnostic import packed, summarize


def rank_heads(word, lexicon, frequencies):
    """Rank distinct terminal heads, retaining ties and unknown evidence."""
    _, heads, _ = summarize(word, packed(word, lexicon))
    scored = []
    for head in heads:
        value = frequencies.get(head, 0)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) or value < 0:
            raise ValueError("invalid frequency")
        scored.append((head, value))
    return tuple(sorted(scored, key=lambda pair: (-pair[1], pair[0])))


def select_head(ranked):
    """Abstain on absent evidence or tied highest frequency."""
    if not ranked or ranked[0][1] == 0:
        return None
    if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
        return None
    return ranked[0][0]


def main():
    lexicon = {"driv", "axel", "lager", "axellager", "drivaxel"}
    word = "drivaxellager"
    for frequencies, expected in (
        ({"lager": 10, "axellager": 2}, "lager"),
        ({"lager": 2, "axellager": 10}, "axellager"),
        ({"lager": 2, "axellager": 2}, None),
        ({}, None),
    ):
        ranked = rank_heads(word, lexicon, frequencies)
        assert {head for head, _ in ranked} == {"lager", "axellager"}
        assert select_head(ranked) == expected
    assert not rank_heads("xyzlager", lexicon, {})
    print("five authored ranking controls passed")


if __name__ == "__main__":
    main()
