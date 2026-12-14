"""Authored Swedish-inspired word-form combinations, NOT licensed gold morphology."""

from dataclasses import dataclass
import hashlib

LEFT = ("barn", "hund", "fisk", "bok", "snö", "tand", "sten", "bil")
S_LEFT = ("skog", "fart", "tid", "land", "väder", "dator")
RIGHT = ("vagn", "hjul", "hus", "tak", "låda", "karta", "lager", "väg")
TAIL = ("plan", "system", "kontroll", "bok")
MONO = ("telefon", "almanacka", "internet", "banan", "metall", "alfabet",
        "nyckel", "rättighet", "beskrivning", "människa", "läkare", "hund", "skog")


@dataclass(frozen=True)
class Row:
    word: str
    surfaces: tuple[str, ...]
    lexemes: tuple[str, ...]
    group: str
    source_id: str
    split: str

    @property
    def cuts(self) -> tuple[int, ...]:
        n = 0
        result = []
        for part in self.surfaces[:-1]:
            n += len(part)
            result.append(n)
        return tuple(result)


def make_fixture() -> tuple[dict[str, int], dict[str, list[Row]]]:
    lexemes = set(LEFT) | set(S_LEFT) | set(RIGHT) | set(TAIL) | set(MONO) | {"arbete"}
    # These are deterministic *arbitrary weights*, NOT corpus frequencies.
    lexicon = {word: 10 + hashlib.sha256(("EXP008|" + word).encode()).digest()[0] % 40
               for word in sorted(lexemes)}
    splits = {name: [] for name in ("train", "validation", "test")}

    def add(group: str, surfaces: tuple[str, ...], lemmas: tuple[str, ...]) -> None:
        word = "".join(surfaces)
        key = f"EXP008|{group}|{word}"
        fold = hashlib.sha256(key.encode()).digest()[0] % 3
        split = ("train", "validation", "test")[fold]
        splits[split].append(Row(word, surfaces, lemmas, group, key, split))

    for a in LEFT:
        for b in RIGHT:
            add("concat2", (a, b), (a, b))
    for a in S_LEFT:
        for b in RIGHT:
            add("link_s2", (a + "s", b), (a, b))
    for b in RIGHT:
        add("drop_e_s2", ("arbets", b), ("arbete", b))
    for a in LEFT[:5]:
        for b in RIGHT[:5]:
            for c in TAIL:
                add("concat3", (a, b, c), (a, b, c))
    for a in S_LEFT[:4]:
        for b in RIGHT[:5]:
            for c in TAIL:
                add("link_s3", (a + "s", b, c), (a, b, c))
    for a in MONO:
        add("known_simplex", (a,), (a,))
    all_rows = [row for subset in splits.values() for row in subset]
    if len({r.word for r in all_rows}) != len(all_rows):
        raise ValueError("duplicate full word")
    if len({r.source_id for r in all_rows}) != len(all_rows):
        raise ValueError("duplicate row identifier")
    if any("".join(r.surfaces) != r.word or len(r.surfaces) != len(r.lexemes)
           for r in all_rows):
        raise ValueError("invalid fixture surface")
    if any(r.word in lexicon for r in all_rows if r.group != "known_simplex"):
        raise ValueError("complete compound leaked into lexicon")
    return lexicon, splits
