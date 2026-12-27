"""Opt-in spelling evidence, never a byte normalizer or entity resolver.

The index owns a caller-supplied vocabulary and reviewed alias pairs. Heuristic
keys retrieve candidates, not identities, and are not calibrated probabilities.
No language data, classification labels, or private corpus are embedded.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import re
from types import MappingProxyType
from typing import Callable, Iterable
import unicodedata


@dataclass(frozen=True)
class VariantKey:
    channel: str
    signature: str
    priority: int
    edits: tuple[str, ...] = ()


@dataclass(frozen=True)
class VariantEvidence:
    kind: str
    channel: str
    priority: int
    query_edits: tuple[str, ...] = ()
    vocabulary_edits: tuple[str, ...] = ()


@dataclass(frozen=True)
class SpellingCandidate:
    form: str
    evidence: tuple[VariantEvidence, ...]


@dataclass(frozen=True)
class SpellingLookup:
    original: str
    trusted_form: str | None
    reason: str
    candidates: tuple[SpellingCandidate, ...]
    total_candidates: int

    @property
    def truncated(self) -> bool:
        return len(self.candidates) < self.total_candidates


KeyBuilder = Callable[[str], tuple[VariantKey, ...]]
_SWEDISH_LETTERS = re.compile(r"[a-zåäö]+", re.ASCII)


def swedish_variant_keys(word: str) -> tuple[VariantKey, ...]:
    """Two deliberately coarse Swedish-style lookup channels.

    Input is NFC + casefolded by the caller/index; this is not transcription,
    pronunciation analysis, a complete historical spelling system, or a claim
    that equal keys have equal meanings. A single embedded 3 is a stylization
    hypothesis only. Other numeric/mixed-script/punctuation forms get no keys.
    """
    if type(word) is not str:
        raise TypeError("word must be a plain string")
    if len(word) < 3:
        return ()
    edits: list[str] = []
    if not _SWEDISH_LETTERS.fullmatch(word):
        if (len(word) < 5 or word.count("3") != 1
                or not re.fullmatch(r"[a-zåäö]+3[a-zåäö]+", word)):
            return ()
        word = word.replace("3", "e")
        edits.append("interior_3_to_e")

    def rewrite(pattern: str, replacement: str, label: str) -> None:
        nonlocal word
        new = re.sub(pattern, replacement, word)
        if new != word:
            edits.append(label)
            word = new

    rewrite(r"^hv", "v", "initial_hv_to_v")
    rewrite(r"fv", "v", "fv_to_v")
    rewrite(r"qv", "kv", "qv_to_kv")
    rewrite(r"w", "v", "w_to_v")
    rewrite(r"(?<=[aeiouyåäö])hr", "r", "vowel_hr_to_r")
    rewrite(r"dt", "tt", "dt_to_tt")
    spelling = VariantKey("spelling", word, 10, tuple(edits))
    rewrite(r"^(?:hj|lj|dj|gj)", "j", "initial_j_spelling")
    rewrite(r"ä", "e", "ä_to_e")
    return (spelling, VariantKey("loose_sound", word, 20, tuple(edits)))


def _token(value: str, max_chars: int) -> str:
    if type(value) is not str or not value or len(value) > max_chars:
        raise ValueError("expected a nonempty bounded token")
    if any(c.isspace() or unicodedata.category(c) in ("Cc", "Cs") for c in value):
        raise ValueError("whitespace, control characters and surrogates are not tokens")
    return value


def _positive_integer(value: int, maximum: int, name: str) -> None:
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError(f"{name} must be an integer in 1..{maximum}")


def _evidence_order(e: VariantEvidence) -> tuple:
    return (e.priority, e.kind, e.channel, e.query_edits, e.vocabulary_edits)


class SpellingVariantIndex:
    """Compile reusable lexical evidence once; callers supply canonical forms.

    With no key_builder, only exact/NFC and reviewed-alias evidence is used.
    With a custom builder, it must be deterministic and side-effect-free.
    The immutable buckets are built once; lookups derive query keys once.
    Exact original and unique normalized forms outrank aliases and heuristics.
    Only exact/normalized or explicitly reviewed unambiguous aliases can
    populate trusted_form; this is a lexical form, never legal entity identity.
    """

    def __init__(
        self, vocabulary: Iterable[str], *,
        reviewed_aliases: Iterable[tuple[str, str]] = (),
        key_builder: KeyBuilder | None = None,
        fold_case: bool = True,
        max_vocabulary: int = 250_000,
        max_aliases: int = 250_000,
        max_token_chars: int = 128,
    ) -> None:
        _positive_integer(max_vocabulary, 1_000_000, "max_vocabulary")
        _positive_integer(max_aliases, 1_000_000, "max_aliases")
        _positive_integer(max_token_chars, 4096, "max_token_chars")
        if type(fold_case) is not bool:
            raise ValueError("fold_case must be boolean")
        if key_builder is not None and not callable(key_builder):
            raise TypeError("key_builder must be callable")
        if isinstance(vocabulary, (str, bytes, bytearray)):
            raise ValueError("vocabulary must contain tokens, not a string")
        self._fold_case = fold_case
        self._max_token_chars = max_token_chars
        self._key_builder = key_builder
        forms: set[str] = set()
        normalized: dict[str, set[str]] = defaultdict(set)
        buckets: dict[tuple[str, str], list[tuple[str, VariantKey]]] = defaultdict(list)
        for i, form in enumerate(vocabulary, 1):
            if i > max_vocabulary:
                raise ValueError("vocabulary budget exceeded")
            _token(form, max_token_chars)
            if form in forms:
                continue
            forms.add(form)
            norm = self._normalize(form)
            normalized[norm].add(form)
            for key in self._keys(norm):
                buckets[key.channel, key.signature].append((form, key))
        if not forms:
            raise ValueError("empty vocabulary")

        aliases: dict[str, set[str]] = defaultdict(set)
        for i, pair in enumerate(reviewed_aliases, 1):
            if i > max_aliases:
                raise ValueError("alias budget exceeded")
            if type(pair) is not tuple or len(pair) != 2:
                raise ValueError("reviewed_aliases must contain (alias, target) tuples")
            alias, target = pair
            _token(alias, max_token_chars)
            _token(target, max_token_chars)
            if target not in forms:
                raise ValueError("alias target must be an original vocabulary form")
            aliases[self._normalize(alias)].add(target)
        self._forms = frozenset(forms)
        self._normalized = MappingProxyType({k: tuple(sorted(v)) for k, v in normalized.items()})
        self._aliases = MappingProxyType({k: tuple(sorted(v)) for k, v in aliases.items()})
        self._buckets = MappingProxyType({k: tuple(sorted(v, key=lambda x: x[0]))
                                          for k, v in buckets.items()})

    def _normalize(self, form: str) -> str:
        norm = unicodedata.normalize("NFC", form)
        return unicodedata.normalize("NFC", norm.casefold()) if self._fold_case else norm

    def _keys(self, word: str) -> tuple[VariantKey, ...]:
        if self._key_builder is None:
            return ()
        keys = self._key_builder(word)
        if type(keys) is not tuple or len(keys) > 8:
            raise ValueError("key builder must return at most eight keys as a tuple")
        seen: set[str] = set()
        for key in keys:
            if (type(key) is not VariantKey or type(key.channel) is not str
                    or not key.channel or len(key.channel) > 64
                    or key.channel in seen or type(key.signature) is not str
                    or not key.signature or len(key.signature) > self._max_token_chars * 4
                    or type(key.priority) is not int or not 10 <= key.priority <= 1000
                    or type(key.edits) is not tuple or len(key.edits) > 32
                    or any(type(edit) is not str or not edit or len(edit) > 128 for edit in key.edits)):
                raise ValueError("invalid or duplicate variant key")
            seen.add(key.channel)
        return keys

    @property
    def max_token_chars(self) -> int:
        """Maximum supported input length in Unicode code points."""
        return self._max_token_chars

    def lookup(self, word: str, *, max_candidates: int = 16) -> SpellingLookup:
        """Return original spelling, ranked proposals, and explicit trust decision."""
        _token(word, self._max_token_chars)
        _positive_integer(max_candidates, 1000, "max_candidates")
        norm = self._normalize(word)
        exact = self._normalized.get(norm, ())
        aliases = self._aliases.get(norm, ())
        evidence: dict[str, list[VariantEvidence]] = defaultdict(list)
        for form in exact:
            direct = form == word
            evidence[form].append(VariantEvidence(
                "exact" if direct else "normalized_exact", "literal", 0 if direct else 1))
        for form in aliases:
            evidence[form].append(VariantEvidence("reviewed_alias", "alias", 2))
        for query_key in self._keys(norm):
            for form, stored_key in self._buckets.get((query_key.channel, query_key.signature), ()):
                evidence[form].append(VariantEvidence(
                    "heuristic", query_key.channel, max(query_key.priority, stored_key.priority),
                    query_key.edits, stored_key.edits))
        if word in self._forms:
            trusted, reason = word, "exact"
        elif len(exact) == 1:
            trusted, reason = exact[0], "normalized_exact"
        elif exact:
            trusted, reason = None, "ambiguous_normalized"
        elif len(aliases) == 1:
            trusted, reason = aliases[0], "reviewed_alias"
        elif aliases:
            trusted, reason = None, "ambiguous_alias"
        elif evidence:
            trusted, reason = None, "heuristic_only"
        else:
            trusted, reason = None, "no_candidate"
        ranked = [SpellingCandidate(form, tuple(sorted(items, key=_evidence_order)))
                  for form, items in evidence.items()]
        ranked.sort(key=lambda c: (c.evidence[0].priority, c.form))
        return SpellingLookup(word, trusted, reason, tuple(ranked[:max_candidates]), len(ranked))
