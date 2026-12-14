"""EXP005 authored synthetic composition fixture; *not* Swedish corpus truth."""

from dataclasses import dataclass
import hashlib

MOD_CUES = ("skog", "åker", "sjöf", "ener")
HEAD_CUES = ("verk", "mät", "plan")
MIDDLES = ("extra", "mellan", "sido", "sam", "inre", "fler")
COUNTS = (2, 3, 4)
ALPHABET = "bcdfghjklmnpqrstvwxyz"
TRACKS = ("cued", "opaque")


@dataclass(frozen=True)
class Row:
    text: str
    components: tuple[str, ...]
    boundaries: tuple[int, ...]  # Unicode-codepoint positions
    label: int
    modifier: str
    head: str
    source_id: str


def component(track: str, role: str, category: int, index: int) -> str:
    if track not in TRACKS or role not in ("modifier", "head"):
        raise ValueError("unsupported fixture track/role")
    if type(category) is not int or type(index) is not int:
        raise ValueError("invalid category/index")
    digest = hashlib.sha256(f"EXP005|{role}|{category}|{index}".encode()).digest()
    root = "".join(ALPHABET[value % len(ALPHABET)] for value in digest[:9])
    if track == "opaque":
        return root
    return (MOD_CUES[category] if role == "modifier" else HEAD_CUES[category]) + root[:5]


def partition(i: int, j: int) -> str | None:
    if {i, j} == {5, 6}:
        return None
    if i == 6 or j == 6:
        return "test_both" if i == j == 6 else ("test_modifier" if i == 6 else "test_head")
    if i == 5 or j == 5:
        return "validation_unseen"
    fold = (i + j) % 5
    return "test_recombination" if fold == 0 else "validation_recombination" if fold == 1 else "train"


def make_splits(track: str) -> dict[str, list[Row]]:
    if track not in TRACKS:
        raise ValueError("unknown fixture track")
    splits = {n: [] for n in ("train", "validation_recombination", "validation_unseen",
                              "test_recombination", "test_modifier", "test_head", "test_both")}
    for left_group in range(4):
        for head_group in range(3):
            for i in range(7):
                for j in range(7):
                    split = partition(i, j)
                    if split is None:
                        continue
                    left = component(track, "modifier", left_group, i)
                    right = component(track, "head", head_group, j)
                    for count in COUNTS:
                        inner = ()
                        if count >= 3:
                            inner += (MIDDLES[(i + 2 * j) % len(MIDDLES)],)
                        if count == 4:
                            inner += (MIDDLES[(2 * i + j + 1) % len(MIDDLES)],)
                        parts = (left, *inner, right)
                        boundaries = tuple(sum(map(len, parts[:k])) for k in range(1, count))
                        key = f"EXP005|{track}|{left_group}|{head_group}|{i}|{j}|{count}"
                        splits[split].append(Row("".join(parts), parts, boundaries,
                                                 left_group * 3 + head_group,
                                                 left, right, key))
    rows = [r for part in splits.values() for r in part]
    if len({r.text for r in rows}) != len(rows):
        raise ValueError("duplicate fixture word surface")
    if len({r.source_id for r in rows}) != len(rows):
        raise ValueError("duplicate fixture row identity")
    return splits
