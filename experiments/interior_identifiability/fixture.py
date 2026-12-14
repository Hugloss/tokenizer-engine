"""EXP006 synthetic, context-disjoint minimal pairs; never real Swedish corpus data."""

from dataclasses import dataclass
import hashlib

CUES = ("åra", "öka", "äta")
COUNTS = (3, 4)
ALPHABET = "bcdfghjklmnpqrstvwxz"
SPLIT_SIZES = {"train": 432, "validation": 144, "test": 144}


@dataclass(frozen=True)
class Row:
    text: str
    components: tuple[str, ...]
    label: int
    context: int
    source_id: str


def opaque(role: str, context: int, category: int = -1, size: int = 9) -> str:
    """Role-separated deterministic pseudostem; no task-relevant label cue."""
    digest = hashlib.sha256(f"EXP006|{role}|{context}|{category}".encode()).digest()
    return "".join(ALPHABET[value % len(ALPHABET)] for value in digest[:size])


def make_splits() -> dict[str, list[Row]]:
    splits: dict[str, list[Row]] = {split: [] for split in SPLIT_SIZES}
    for context in range(120):
        split = "train" if context < 72 else "validation" if context < 96 else "test"
        left = "lv" + opaque("left", context)
        right = "ht" + opaque("right", context)
        neutral = "nm" + opaque("neutral", context)
        for count in COUNTS:
            for label, cue in enumerate(CUES):
                target = cue + opaque("target", context, label)
                parts = (left, target, right) if count == 3 else (left, target, neutral, right)
                splits[split].append(Row(
                    text="".join(parts), components=parts, label=label, context=context,
                    source_id=f"EXP006:{context}:{count}:{label}"))
    return splits
