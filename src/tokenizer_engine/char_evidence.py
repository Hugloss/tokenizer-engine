"""Task-neutral prepared character n-gram evidence over caller-owned documents.

No class labels, taxonomies, stopwords, source data or pretrained weights.
This is a nonreversible lexical view; preserve source UTF-8 separately.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from math import fsum, isfinite, log, sqrt
from types import MappingProxyType
from typing import Iterable, Mapping

from .sense_fusion import word_spans


@dataclass(frozen=True, repr=False)
class PreparedCharQuery:
    """One query's reusable derived grams/norm, tied to a fitted profile."""

    grams: frozenset[str] = field(repr=False)
    squared_norm: float = field(repr=False)
    _profile: object = field(repr=False, compare=False)

    def __getstate__(self):
        raise TypeError("prepared lexical evidence must remain in caller memory")


@dataclass(frozen=True, repr=False)
class CompiledCharEvidence:
    """TRAIN-only DF/weights and immutable per-document features, no labels.

    Fitted lexical types may be private. No default repr or pickle export.
    Caller must independently review training rights and split isolation.
    """

    documents: int
    fold_case: bool
    gram_sizes: tuple[int, ...]
    max_text_chars: int
    _grams: tuple[frozenset[str], ...] = field(repr=False)
    _weights_sq: Mapping[str, float] = field(repr=False)
    _norms_sq: tuple[float, ...] = field(repr=False)
    _unseen_sq: float = field(repr=False)

    def __getstate__(self):
        raise TypeError("fitted lexical evidence must remain in caller memory")

    def prepare(self, text: str) -> PreparedCharQuery:
        """Scan a query once; preserve the result for many comparisons."""
        if type(text) is not str or len(text) > self.max_text_chars:
            raise ValueError("query exceeds the fitted bounded text policy")
        gram_set = within_word_ngrams(text, fold_case=self.fold_case,
                                      gram_sizes=self.gram_sizes)
        qnorm = fsum(self._weights_sq.get(g, self._unseen_sq)
                     for g in sorted(gram_set))
        return PreparedCharQuery(gram_set, qnorm, self)

    def _checked_query(self, query: PreparedCharQuery) -> None:
        if type(query) is not PreparedCharQuery or query._profile is not self:
            raise ValueError("prepared query must belong to this TRAIN profile")

    def cosines(self, query: PreparedCharQuery) -> tuple[float, ...]:
        """Cosine against every TRAIN exemplar in original caller order."""
        self._checked_query(query)
        if query.squared_norm <= 0:
            return (0.0,) * self.documents
        result = []
        for candidate, tnorm in zip(self._grams, self._norms_sq, strict=True):
            dot = fsum(self._weights_sq[g] for g in sorted(query.grams & candidate))
            result.append(dot / sqrt(query.squared_norm * tnorm) if tnorm else 0.0)
        return tuple(result)

    def shared_grams(self, query: PreparedCharQuery, train_index: int) -> frozenset[str]:
        """Opt-in **sensitive** exact shared grams for a downstream reviewer."""
        self._checked_query(query)
        if type(train_index) is not int or not 0 <= train_index < self.documents:
            raise ValueError("training exemplar index outside fitted inventory")
        return query.grams & self._grams[train_index]

    def train_grams(self, train_index: int) -> frozenset[str]:
        """Expose caller's derived TRAIN evidence; never export private forms."""
        if type(train_index) is not int or not 0 <= train_index < self.documents:
            raise ValueError("training exemplar index outside fitted inventory")
        return self._grams[train_index]


def _valid_sizes(sizes: tuple[int, ...]) -> None:
    if (type(sizes) is not tuple or not 1 <= len(sizes) <= 8
            or any(type(v) is not int or not 1 <= v <= 8 for v in sizes)
            or tuple(sorted(set(sizes))) != sizes):
        raise ValueError("gram sizes must be a sorted unique tuple of integers in 1..8")


def within_word_ngrams(text: str, *, fold_case: bool = True,
                       gram_sizes: tuple[int, ...] = (3, 4, 5)) -> frozenset[str]:
    """Binary n-grams padded per original Unicode word; no token crossing."""
    if type(text) is not str or type(fold_case) is not bool:
        raise ValueError("plain text and explicit boolean case policy required")
    _valid_sizes(gram_sizes)
    # Reuse the shared word-spans parser, which already validates strict UTF-8.
    result: set[str] = set()
    for span in word_spans(text):
        padded = " " + (span.surface.casefold() if fold_case else span.surface) + " "
        for n in gram_sizes:
            result.update(padded[i:i + n] for i in range(len(padded) - n + 1))
    return frozenset(result)


def compile_char_evidence(documents: Iterable[str], *, fold_case: bool = True,
                          gram_sizes: tuple[int, ...] = (3, 4, 5),
                          max_documents: int = 30_000,
                          max_document_chars: int = 20_000,
                          max_vocabulary: int = 250_000) -> CompiledCharEvidence:
    """One bounded TRAIN-only source scan, with reusable derived statistics."""
    if isinstance(documents, (str, bytes, bytearray)) or type(fold_case) is not bool:
        raise ValueError("finite TRAIN documents and boolean case policy required")
    _valid_sizes(gram_sizes)
    for limit in (max_documents, max_document_chars, max_vocabulary):
        if type(limit) is not int or limit < 1:
            raise ValueError("all source and vocabulary budgets must be positive integers")
    prepared: list[frozenset[str]] = []
    df: Counter[str] = Counter()
    for document in documents:
        if len(prepared) >= max_documents:
            raise ValueError("TRAIN document budget exceeded")
        if type(document) is not str or not 0 < len(document) <= max_document_chars:
            raise ValueError("TRAIN document is invalid or overlong")
        grams = within_word_ngrams(document, fold_case=fold_case,
                                   gram_sizes=gram_sizes)
        prepared.append(grams)
        df.update(grams)
        if len(df) > max_vocabulary:
            raise ValueError("TRAIN vocabulary budget exceeded")
    n = len(prepared)
    if n == 0:
        raise ValueError("cannot fit empty TRAIN corpus")
    weight_sq = {gram: (1 + log((n + 1) / (count + 1))) ** 2
                 for gram, count in df.items()}
    norms = tuple(fsum(weight_sq[g] for g in sorted(grams))
                  for grams in prepared)
    return CompiledCharEvidence(n, fold_case, gram_sizes, max_document_chars, tuple(prepared),
                                MappingProxyType(weight_sq), norms,
                                (1 + log(n + 1)) ** 2)
