"""Task-neutral exact/contextual spelling evidence over caller-tokenized text.

No document labels, corpus, tokenizer, or entity resolution. Literal tokens
are kept verbatim. Natural-word keys are NFC + casefolded and weak variants
are only sought for out-of-vocabulary words. Fit and query preparation are
explicit reusable steps; candidate scoring never revisits the source text.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
import math
from types import MappingProxyType
from typing import Iterable, Mapping
import unicodedata

from .spelling_variants import KeyBuilder, SpellingCandidate, SpellingVariantIndex

TermKey = tuple[str, str]


@dataclass(frozen=True)
class LexicalToken:
    surface: str
    kind: str  # "word" or "literal", explicitly assigned by the caller


@dataclass(frozen=True)
class VariantGroup:
    source: TermKey
    candidates: tuple[SpellingCandidate, ...]
    total_candidates: int

    @property
    def truncated(self) -> bool:
        return len(self.candidates) < self.total_candidates


@dataclass(frozen=True)
class PreparedVariantQuery:
    original: tuple[LexicalToken, ...] = field(repr=False)
    exact_terms: frozenset[TermKey]
    groups: tuple[VariantGroup, ...]
    _owner: object = field(repr=False, compare=False)


@dataclass(frozen=True)
class VariantContribution:
    source: TermKey
    target: TermKey
    priority: int
    channel: str
    weight: float


@dataclass(frozen=True)
class RetrievalScore:
    score: float
    exact_score: float
    variant_score: float
    exact_matches: tuple[TermKey, ...]
    variant_matches: tuple[VariantContribution, ...]
    variant_enabled: bool


def _positive(value: int, maximum: int, name: str) -> None:
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError(f"{name} must be an integer in 1..{maximum}")


def _token_key(token: LexicalToken, max_chars: int) -> TermKey:
    if type(token) is not LexicalToken or type(token.kind) is not str or token.kind not in ("word", "literal"):
        raise ValueError("expected an explicitly typed LexicalToken")
    surface = token.surface
    if type(surface) is not str or not surface or len(surface) > max_chars:
        raise ValueError("invalid or overlong token surface")
    if any(c.isspace() or unicodedata.category(c) in ("Cc", "Cs") for c in surface):
        raise ValueError("token contains whitespace, controls or invalid Unicode")
    if token.kind == "literal":
        return ("literal", surface)
    normalized = unicodedata.normalize("NFC", unicodedata.normalize("NFC", surface).casefold())
    if len(normalized) > max_chars:
        raise ValueError("normalized token exceeds length budget")
    return ("word", normalized)


class VariantRetrievalIndex:
    """Immutable derived train features and reusable query evidence.

    The caller decides which tokens are natural words and which are exact
    literals, e.g. manufacturer part IDs. This cannot infer those boundaries.
    Contextual scores require positive exact overlap in the scored document.
    Greedy weak assignment is deterministic, not an optimal matching solver.
    """

    def __init__(
        self, documents: Iterable[Iterable[LexicalToken]], *,
        key_builder: KeyBuilder | None = None,
        max_documents: int = 100_000,
        max_tokens_per_document: int = 4096,
        max_vocabulary: int = 250_000,
        max_token_chars: int = 128,
    ) -> None:
        _positive(max_documents, 1_000_000, "max_documents")
        _positive(max_tokens_per_document, 100_000, "max_tokens_per_document")
        _positive(max_vocabulary, 1_000_000, "max_vocabulary")
        _positive(max_token_chars, 4096, "max_token_chars")
        if key_builder is not None and not callable(key_builder):
            raise TypeError("key_builder must be callable")
        self._max_tokens = max_tokens_per_document
        self._max_chars = max_token_chars
        self._owner = object()
        terms: list[frozenset[TermKey]] = []
        df: Counter[TermKey] = Counter()
        for i, doc in enumerate(documents, 1):
            if i > max_documents:
                raise ValueError("document budget exceeded")
            _, keys = self._prepare_tokens(doc)
            terms.append(keys)
            df.update(keys)
            if len(df) > max_vocabulary:
                raise ValueError("vocabulary budget exceeded")
        if not terms or not df:
            raise ValueError("training requires at least one document and term")
        self._terms = tuple(terms)
        self._df = MappingProxyType(dict(df))
        self._idf = MappingProxyType({
            k: math.log((len(terms) + 1) / (count + 1)) for k, count in df.items()
        })
        words = sorted(text for kind, text in df if kind == "word")
        self._spelling = (SpellingVariantIndex(
            words, key_builder=key_builder, fold_case=False,
            max_vocabulary=max_vocabulary, max_token_chars=max_token_chars,
        ) if words else None)

    @property
    def document_terms(self) -> tuple[frozenset[TermKey], ...]:
        """Source-free, in original training document order."""
        return self._terms

    @property
    def document_frequency(self) -> Mapping[TermKey, int]:
        return self._df

    @property
    def idf_weights(self) -> Mapping[TermKey, float]:
        return self._idf

    def _prepare_tokens(self, tokens: Iterable[LexicalToken]) -> tuple[
        tuple[LexicalToken, ...], frozenset[TermKey]
    ]:
        original = []
        keys = set()
        for i, token in enumerate(tokens, 1):
            if i > self._max_tokens:
                raise ValueError("token budget exceeded")
            keys.add(_token_key(token, self._max_chars))
            original.append(token)
        return tuple(original), frozenset(keys)

    def prepare_query(self, tokens: Iterable[LexicalToken], *,
                      max_candidates: int = 16) -> PreparedVariantQuery:
        _positive(max_candidates, 1000, "max_candidates")
        original, keys = self._prepare_tokens(tokens)
        exact = frozenset(keys & self._df.keys())
        groups = []
        if self._spelling is not None:
            for source in sorted(keys - exact):
                if source[0] != "word":
                    continue
                lookup = self._spelling.lookup(source[1], max_candidates=max_candidates)
                if lookup.total_candidates:
                    groups.append(VariantGroup(source, lookup.candidates, lookup.total_candidates))
        return PreparedVariantQuery(original, exact, tuple(groups), self._owner)

    def score(self, query: PreparedVariantQuery, document_index: int, *,
              mode: str = "contextual", variant_weight: float = 0.5) -> RetrievalScore:
        if type(query) is not PreparedVariantQuery or query._owner is not self._owner:
            raise ValueError("query must be prepared by this index")
        if type(document_index) is not int or not 0 <= document_index < len(self._terms):
            raise ValueError("document index is out of range")
        if mode not in ("exact", "ungated", "contextual"):
            raise ValueError("unknown retrieval mode")
        if (type(variant_weight) not in (int, float) or not math.isfinite(variant_weight)
                or not 0 <= variant_weight <= 1):
            raise ValueError("variant_weight must be finite and in [0,1]")
        doc = self._terms[document_index]
        exact_matches = tuple(sorted(query.exact_terms & doc))
        exact_score = math.fsum(self._idf[k] for k in exact_matches)
        enabled = (variant_weight > 0 and
                   (mode == "ungated" or (mode == "contextual" and exact_score > 0)))
        pairs = []
        if enabled:
            for group in query.groups:
                if group.truncated:
                    continue
                for candidate in group.candidates:
                    target = ("word", candidate.form)
                    if target in doc and target not in query.exact_terms:
                        weight = self._idf[target] * variant_weight
                        if weight > 0:
                            evidence = candidate.evidence[0]
                            pairs.append(VariantContribution(group.source, target, evidence.priority,
                                                             evidence.channel, weight))
        pairs.sort(key=lambda c: (c.priority, -c.weight, c.source, c.target, c.channel))
        used_sources: set[TermKey] = set()
        used_targets: set[TermKey] = set()
        matched = []
        for pair in pairs:
            if pair.source in used_sources or pair.target in used_targets:
                continue
            used_sources.add(pair.source)
            used_targets.add(pair.target)
            matched.append(pair)
        variant_score = math.fsum(m.weight for m in matched)
        return RetrievalScore(math.fsum((exact_score, variant_score)), exact_score, variant_score,
                              exact_matches, tuple(matched), enabled)
