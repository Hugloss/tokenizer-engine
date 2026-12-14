"""Frozen deterministic fictional evidence for WSD002 (NOT real Swedish).

Generates authored pseudo-evidence from specified reliability probabilities.
Cohorts are independent RNG streams, not publisher/source-disjoint language.
"""

from dataclasses import dataclass
import random

from tokenizer_engine.sense_router import EvidenceSignal


SENSES = ("travel", "demolition")
SEED = {"train": 12021, "validation": 12022, "test": 12023, "shift": 12024}
SIZE = {"train": 400, "validation": 150, "test": 150, "shift": 150}
FAMILIES = ("syntax", "lexicon", "semantic", "statistical", "noise")
STRENGTH = (2.2, 1.8, 1.6, 1.5, 2.1)
RELIABILITY = (0.83, 0.72, 0.65, 0.60, 0.30)
SHIFT_RELIABILITY = (0.56, 0.72, 0.65, 0.60, 0.75)


@dataclass(frozen=True)
class Case:
    case_id: str
    split: str
    gold: str | None
    signals: tuple[EvidenceSignal, ...]


def cases(split: str) -> tuple[Case, ...]:
    if split not in SEED:
        raise ValueError("unknown frozen split")
    rng = random.Random(SEED[split])
    reliability = SHIFT_RELIABILITY if split == "shift" else RELIABILITY
    rows = []
    for i in range(SIZE[split]):
        # Every seventh example is intentionally ambiguous. The others have
        # balanced class identities and deliberately noisy pseudo-providers.
        gold = None if i % 7 == 0 else SENSES[i % 2]
        votes = []
        for family, strength, accuracy in zip(FAMILIES, STRENGTH, reliability):
            if gold is None:
                reported = SENSES[int(rng.random() >= 0.5)]
            else:
                correct = rng.random() < accuracy
                reported = gold if correct else SENSES[1 - SENSES.index(gold)]
            providers = ("bpe", "unigram", "wordpiece") if family == "statistical" else (family + "-toy",)
            for provider in providers:
                votes.append(EvidenceSignal(reported, provider, family, strength,
                                            "fictional independent sample"))
        rows.append(Case(f"{split}-{i:04d}", split, gold, tuple(votes)))
    return tuple(rows)
