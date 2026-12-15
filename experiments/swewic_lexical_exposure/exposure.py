"""WSD019 — Train-only exact-focus surface exposure, without lexical disclosure.

This is SOURCE ANALYSIS, not a lexical meaning predictor or a lemma
normalizer. Only NFC(casefold(original focus surface)) membership is used.
The original TRAIN/DEV forms remain private in-memory runtime evidence;
neither source strings nor hashed per-token identifiers enter receipts.
"""
from dataclasses import dataclass
import unicodedata

from experiments.swewic_evaluation.source_preflight import ReadSplit, WiCPair


EXPOSURES = ("both_seen", "one_seen", "neither_seen")


def _surface(value: str) -> str:
    """Canonical spelling *only*: no stemming, equivalence or transliteration."""
    if type(value) is not str or not value or len(value) > 4096:
        raise ValueError("invalid bounded source focus form")
    try:
        value.encode("utf-8", "strict")
    except UnicodeEncodeError as exc:
        raise ValueError("invalid Unicode scalar in original focus form") from exc
    return unicodedata.normalize("NFC", value.casefold())


@dataclass(frozen=True, slots=True)
class PairExposure:
    """Boolean/ordinal statistics suitable for source-redacted receipts."""

    train_exposure: str
    within_pair_same_surface: bool
    router_both_compatible: bool
    dev_any_seen: bool | None


class ExactSurfaceIndex:
    """Compile caller-owned original focus surfaces once, expose membership only.

    The private forms set exists only in this Python process. Accessing a
    direct interpreter object's private fields is possible; this is NOT a
    security sandbox. Never serialize the index, or put it in a public
    artifact. Do not release hashes of original rare surface strings.
    """

    __slots__ = ("source_sha256", "split", "forms_count", "_forms")

    def __init__(self, source: ReadSplit, *, required_split: str):
        if (not isinstance(source, ReadSplit)
                or source.name != required_split
                or required_split not in ("train", "dev")
                or not source.cases or source.size > 100_000):
            raise ValueError("source index requires one nonempty TRAIN or DEV split")
        forms = set()
        for pair in source.cases:
            if type(pair) is not WiCPair:
                raise TypeError("expected original parsed WiC pair")
            forms.add(_surface(pair.first.mention.surface))
            forms.add(_surface(pair.second.mention.surface))
        self._forms = frozenset(forms)
        self.forms_count = len(forms)
        self.source_sha256 = source.source_sha256
        self.split = required_split

    def contains(self, source_surface: str) -> bool:
        """Explicit read-only membership; no public original vocabulary export."""
        return _surface(source_surface) in self._forms

    def describe(
        self, pair: WiCPair, *, dev_index: "ExactSurfaceIndex | None" = None,
    ) -> PairExposure:
        if type(pair) is not WiCPair or self.split != "train":
            raise ValueError("expected a parsed WiC pair with a TRAIN-only index")
        if dev_index is not None and (
            type(dev_index) is not ExactSurfaceIndex
            or dev_index.split != "dev"
        ):
            raise ValueError("secondary vocabulary must be DEV-only original")
        a = _surface(pair.first.mention.surface)
        b = _surface(pair.second.mention.surface)
        hit_a, hit_b = a in self._forms, b in self._forms
        exposure = (
            "both_seen" if hit_a and hit_b
            else "one_seen" if hit_a or hit_b
            else "neither_seen"
        )
        return PairExposure(
            exposure, a == b,
            pair.first.router_compatible and pair.second.router_compatible,
            (a in dev_index._forms or b in dev_index._forms)
            if dev_index is not None else None,
        )
