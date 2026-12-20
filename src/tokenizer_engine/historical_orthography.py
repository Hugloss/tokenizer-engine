"""Opt-in historical spelling evidence; never rewrites the input surface."""
from dataclasses import dataclass
from types import MappingProxyType
from collections.abc import Iterable
import unicodedata


def _key(value: str) -> str:
    return unicodedata.normalize("NFC", value).casefold()


@dataclass(frozen=True)
class HistoricalEvidence:
    source: str
    target: str
    language: str
    relation: str
    provenance: str


@dataclass(frozen=True)
class HistoricalAnalysis:
    surface: str
    candidates: tuple[HistoricalEvidence, ...]

    @property
    def surface_bytes(self) -> bytes:
        return self.surface.encode("utf-8")

    @property
    def suggested_spelling(self) -> str | None:
        """Unique spelling hypothesis, not a semantic or rewrite decision."""
        if not self.candidates or any(
            row.relation != "spelling" for row in self.candidates
        ):
            return None
        targets = {row.target for row in self.candidates}
        return next(iter(targets)) if len(targets) == 1 else None


class HistoricalIndex:
    """Caller-supplied evidence indexed once; explicit source language required."""

    def __init__(self, evidence: Iterable[HistoricalEvidence]):
        index: dict[tuple[str, str], list[HistoricalEvidence]] = {}
        for row in evidence:
            if not isinstance(row, HistoricalEvidence):
                raise TypeError("expected HistoricalEvidence")
            if any(not isinstance(value, str) or not value.strip() for value in (
                row.source, row.target, row.language, row.relation, row.provenance
            )):
                raise ValueError("evidence fields must be nonempty strings")
            row.source.encode("utf-8")
            row.target.encode("utf-8")
            if row.relation not in {"spelling", "inflection", "cognate", "semantic"}:
                raise ValueError("unknown relation")
            bucket = index.setdefault((_key(row.language), _key(row.source)), [])
            if row not in bucket:
                bucket.append(row)
        self._index = MappingProxyType({key: tuple(rows) for key, rows in index.items()})

    def analyze(self, surface: str, *, language: str | None = None) -> HistoricalAnalysis:
        surface.encode("utf-8")
        candidates = () if language is None else self._index.get(
            (_key(language), _key(surface)), ()
        )
        return HistoricalAnalysis(surface, candidates)
