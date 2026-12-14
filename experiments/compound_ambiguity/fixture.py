"""EXP009: authored, *semantically unidentifiable* lexical collision fixture.

An intended 'simplex' or 'compound' annotation is deliberately NOT inferable
from the surface or frequency values. This is a risk/tradeoff diagnostic.
"""
from dataclasses import dataclass

LETTERS = "abcdefghijkl"
LEFT = tuple("kl" + c + "va" for c in LETTERS)
RIGHT = tuple("tr" + c + "na" for c in LETTERS)


@dataclass(frozen=True)
class Row:
    word: str
    cuts: tuple[int, ...]
    lexemes: tuple[str | None, ...]
    group: str
    source_id: str
    split: str


def make_fixture() -> tuple[dict[str, int], dict[str, list[Row]]]:
    """312 authored words, 104 in each disjoint train/validation/test fold."""
    vocab = {word: 1000 for word in (*LEFT, *RIGHT)}
    splits = {name: [] for name in ("train", "validation", "test")}
    def add(split: str, word: str, cuts: tuple[int, ...],
            lemmas: tuple[str | None, ...], group: str) -> None:
        splits[split].append(Row(word,cuts,lemmas,group,"EXP009|"+group+"|"+word,split))
    for i,left in enumerate(LEFT):
        for j,right in enumerate(RIGHT):
            fold = ("train", "validation", "test")[(i*12+j)%3]
            whole=left+right
            vocab[whole]=1
            if (i+j)%2 == 0:
                add(fold,whole,(),(whole,),"collision_simplex")
            else:
                add(fold,whole,(len(left),),(left,right),"collision_compound")
            add(fold,left+"s"+right,(len(left)+1,),(left,right),"novel_s_compound")
    for j in range(12):
        fold=("train","validation","test")[j%3]
        whole="np"+LETTERS[j]+"zz"
        vocab[whole]=1
        add(fold,whole,(),(whole,),"whole_only")
        unknown="qq"+LETTERS[j]+"xx"
        add(fold,unknown,(),(None,),"unknown")
    all_rows=[row for rows in splits.values() for row in rows]
    if len(all_rows)!=312 or any(len(rows)!=104 for rows in splits.values()):
        raise ValueError("unexpected fixture population")
    if len({r.word for r in all_rows})!=len(all_rows):
        raise ValueError("duplicate full word")
    if any(row.group=="novel_s_compound" and row.word in vocab for row in all_rows):
        raise ValueError("novel compound leaked into lexicon")
    for split,rows in splits.items():
        counts={group:sum(row.group==group for row in rows) for group in
                ("collision_simplex","collision_compound","novel_s_compound","whole_only","unknown")}
        if counts!={"collision_simplex":24,"collision_compound":24,
                    "novel_s_compound":48,"whole_only":4,"unknown":4}:
            raise ValueError("unbalanced authored groups")
    return vocab,splits
