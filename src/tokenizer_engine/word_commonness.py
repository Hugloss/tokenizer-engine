"""Task-neutral, TRAIN-only document-frequency evidence for word retrieval.

No stopword list, class labels, normalization corpus or publisher data is bundled.
The caller owns source/rights checks, split isolation and case-sensitivity policy.
Unlike byte-exact tokenization, this is a derived, nonreversible lexical view.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from math import isfinite, log
from types import MappingProxyType
from typing import Iterable, Mapping

from .sense_fusion import word_spans


@dataclass(frozen=True, repr=False)
class PreparedWords:
    """Prepared lexical set; retains the fitted profile, never raw source spans."""

    words: frozenset[str]
    fold_case: bool
    # Retain exact profile identity, not a publishable digest of private words.
    _profile: object | None = field(default=None, repr=False, compare=False)


@dataclass(frozen=True, repr=False)
class WordCommonnessProfile:
    """Immutable reuse of one corpus pass; tokens may themselves be private."""

    documents: int
    document_frequency: Mapping[str, int]
    term_frequency: Mapping[str, int]
    fold_case: bool
    idf_weights: Mapping[str, float]
    unseen_idf: float

    def _key(self, word: str) -> str:
        if type(word) is not str or not word:
            raise ValueError("a nonempty word is required")
        word.encode("utf-8", "strict")
        return word.casefold() if self.fold_case else word

    def df(self, word: str) -> int:
        return self.document_frequency.get(self._key(word), 0)

    def idf(self, word: str) -> float:
        """Nonnegative smoothed information weight: seen everywhere => 0.

        Not a calibrated semantic relevance or supervised feature importance.
        Unknown words receive the highest weight, but cannot match a known
        candidate unless the caller supplied that word in the candidate.
        """
        return self.idf_weights.get(self._key(word), self.unseen_idf)

    def common(self, *, minimum_share: float = 0.75,
               minimum_documents: int = 2) -> tuple[str, ...]:
        """Document-frequency-ranked common forms; never log private results."""
        if type(minimum_share) not in (int, float) or not isfinite(minimum_share) or not 0 < minimum_share <= 1:
            raise ValueError("minimum_share must be finite and in (0, 1]")
        if type(minimum_documents) is not int or minimum_documents < 1:
            raise ValueError("minimum_documents must be positive")
        return tuple(sorted((word for word, count in self.document_frequency.items()
                             if count >= minimum_documents and count / self.documents >= minimum_share),
                            key=lambda word: (-self.document_frequency[word], word)))


def _words(text: str, fold_case: bool) -> frozenset[str]:
    if type(text) is not str:
        raise ValueError("document must be a plain string")
    return frozenset(span.surface.casefold() if fold_case else span.surface
                     for span in word_spans(text))


def fit_word_commonness(documents: Iterable[str], *, fold_case: bool = True,
                        max_documents: int = 100_000,
                        max_document_chars: int = 16_000,
                        max_vocabulary: int = 250_000) -> WordCommonnessProfile:
    """Fit word DF with a single bounded pass over caller-approved documents.

    Repeated appearances inside one document count once in DF. No labels,
    validation or TEST strings should be present. The returned vocabulary is
    sensitive if fitted to a private corpus and must stay in the private scope.
    """
    if isinstance(documents, (str, bytes, bytearray)):
        raise ValueError("documents must be a collection of document strings")
    if type(fold_case) is not bool:
        raise ValueError("fold_case must be boolean")
    for value, name in ((max_documents, "max_documents"),
                        (max_document_chars, "max_document_chars"),
                        (max_vocabulary, "max_vocabulary")):
        if type(value) is not int or value < 1:
            raise ValueError(f"{name} must be a positive integer")
    df: Counter[str] = Counter()
    tf: Counter[str] = Counter()
    count = 0
    for document in documents:
        count += 1
        if count > max_documents:
            raise ValueError("document budget exceeded")
        if type(document) is not str or len(document) > max_document_chars:
            raise ValueError("invalid or overlong document")
        # Read each document once, tokenizing it once; token repetitions are
        # useful for TF but cannot inflate document frequency.
        spans = word_spans(document)
        terms = tuple(span.surface.casefold() if fold_case else span.surface
                      for span in spans)
        df.update(set(terms))
        tf.update(terms)
        if len(df) > max_vocabulary:
            raise ValueError("vocabulary budget exceeded")
    if count == 0:
        raise ValueError("cannot fit commonness on an empty corpus")
    weights = {word: log((count + 1) / (frequency + 1))
               for word, frequency in df.items()}
    return WordCommonnessProfile(count, MappingProxyType(dict(df)),
                                 MappingProxyType(dict(tf)), fold_case,
                                 MappingProxyType(weights), log(count + 1))


def prepare_words(text: str, profile: WordCommonnessProfile) -> PreparedWords:
    """Parse an approved string once; retain just its reusable lexical set."""
    if type(profile) is not WordCommonnessProfile:
        raise TypeError("expected a fitted WordCommonnessProfile")
    return PreparedWords(_words(text, profile.fold_case), profile.fold_case, profile)


def prepared_lexical_overlap(query: PreparedWords, candidate: PreparedWords,
                             profile: WordCommonnessProfile, *,
                             weighting: str = "idf") -> float:
    """Reuse prepared lexical sets for many query-to-candidate comparisons."""
    if type(profile) is not WordCommonnessProfile:
        raise TypeError("expected a fitted WordCommonnessProfile")
    if (type(query) is not PreparedWords or type(candidate) is not PreparedWords
            or query.fold_case != profile.fold_case
            or candidate.fold_case != profile.fold_case
            or query._profile is not profile
            or candidate._profile is not profile):
        raise ValueError("prepared lexical forms must share the fitted profile and case policy")
    if weighting not in ("uniform", "idf"):
        raise ValueError("weighting must be uniform or idf")
    common = query.words & candidate.words
    if weighting == "uniform":
        return float(len(common))
    return sum(profile.idf_weights.get(word, profile.unseen_idf)
               for word in sorted(common))


def lexical_overlap(query: str, candidate: str, profile: WordCommonnessProfile, *,
                    weighting: str = "idf") -> float:
    """Sum query/candidate shared word weights; no destructive word removal.

    This is a task-neutral retrieval diagnostic, not a classifier or a
    probability. The query-dependent normalizer is intentionally omitted:
    it cannot change the order of candidate scores for one query.
    """
    return prepared_lexical_overlap(prepare_words(query, profile),
                                    prepare_words(candidate, profile), profile,
                                    weighting=weighting)
