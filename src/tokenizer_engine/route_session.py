"""Opt-in, bounded per-word codec evidence reuse for repeated compound routes.

No global caching, normalization, lexical rescans or LM-quality claims.
The callback pair must be deterministic and unchanged for this session's life.
Distinct codec versions and words require independent session instances.
"""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from itertools import islice
from types import MappingProxyType

from .compounds import CompoundDecision
from .compound_routing import CompoundTokenRoute, TokenIDs, route_decision


@dataclass(frozen=True)
class RouteReuseStats:
    """Underlying callback calls, not the router's logical per-call counters."""

    encoder_calls: int
    decoder_calls: int
    encoder_cache_hits: int
    decoder_cache_hits: int
    skipped_admissions: int
    cached_entries: int
    cached_token_ids: int
    cached_text_bytes: int


class RouteReuseSession:
    """Reuse exact encoder/decoder evidence across ranked depths for ONE word.

    The original route_decision continues to validate each candidate and its
    ordinary decoder, and all its public per-call counters remain unchanged.
    Cache contents are explicit read-only views. No automatic cross-document
    or cross-codec cache sharing occurs.

    Memory budgets are conservative caps on ID counts and UTF-8 source/result
    bytes, not a byte-perfect Python-object heap measurement. If exhausted,
    new values are simply not cached; routing behavior is unaffected.
    """

    __slots__ = (
        "_word", "_original", "_encode", "_decode", "_max_token_ids",
        "_max_cache_entries", "_max_cached_ids", "_max_cached_text_bytes",
        "_encoded", "_decoded", "_cached_ids", "_cached_text",
        "_encode_calls", "_decode_calls", "_encode_hits", "_decode_hits",
        "_skipped",
    )

    _BOUND_FIELDS = frozenset({
        "_word", "_original", "_encode", "_decode", "_max_token_ids",
        "_max_cache_entries", "_max_cached_ids", "_max_cached_text_bytes",
        "_encoded", "_decoded",
    })

    def __setattr__(self, name: str, value: object) -> None:
        # Prevent accidental re-binding of the exact source word, codec or
        # cache containers after setup. Counters and cache contents remain
        # intentionally mutable within this explicitly scoped session.
        if name in self._BOUND_FIELDS and hasattr(self, name):
            raise AttributeError("session source, codec and cache binding are immutable")
        object.__setattr__(self, name, value)

    def __init__(
        self,
        word: str,
        encode: Callable[[str], Iterable[int]],
        decode: Callable[[list[int]], str],
        *,
        max_token_ids: int = 65536,
        max_cache_entries: int = 256,
        max_cached_ids: int = 131072,
        max_cached_text_bytes: int = 1_048_576,
    ) -> None:
        if type(word) is not str:
            raise TypeError("word must be a string")
        try:
            original = word.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise ValueError("word must be valid UTF-8") from exc
        if not callable(encode) or not callable(decode):
            raise TypeError("encode and decode must be callable")
        for value, name, maximum in (
            (max_token_ids, "max_token_ids", 1_000_000),
            (max_cache_entries, "max_cache_entries", 1_000_000),
            (max_cached_ids, "max_cached_ids", 10_000_000),
            (max_cached_text_bytes, "max_cached_text_bytes", 100_000_000),
        ):
            if type(value) is not int or not 1 <= value <= maximum:
                raise ValueError(f"{name} must be an integer in 1..{maximum}")
        self._word = word
        self._original = original
        self._encode = encode
        self._decode = decode
        self._max_token_ids = max_token_ids
        self._max_cache_entries = max_cache_entries
        self._max_cached_ids = max_cached_ids
        self._max_cached_text_bytes = max_cached_text_bytes
        self._encoded: dict[str, TokenIDs] = {}
        self._decoded: dict[TokenIDs, str] = {}
        self._cached_ids = self._cached_text = 0
        self._encode_calls = self._decode_calls = 0
        self._encode_hits = self._decode_hits = self._skipped = 0

    @property
    def word(self) -> str:
        return self._word

    @property
    def encoded_surfaces(self) -> Mapping[str, TokenIDs]:
        """Live read-only view of successfully encoded, reusable surfaces."""
        return MappingProxyType(self._encoded)

    @property
    def decoded_ids(self) -> Mapping[TokenIDs, str]:
        """Live read-only view of ID streams reconstructed to original bytes."""
        return MappingProxyType(self._decoded)

    @property
    def stats(self) -> RouteReuseStats:
        return RouteReuseStats(
            encoder_calls=self._encode_calls,
            decoder_calls=self._decode_calls,
            encoder_cache_hits=self._encode_hits,
            decoder_cache_hits=self._decode_hits,
            skipped_admissions=self._skipped,
            cached_entries=len(self._encoded) + len(self._decoded),
            cached_token_ids=self._cached_ids,
            cached_text_bytes=self._cached_text,
        )

    def _may_store(self, ids: int, text_bytes: int) -> bool:
        if (len(self._encoded) + len(self._decoded) >= self._max_cache_entries
                or self._cached_ids + ids > self._max_cached_ids
                or self._cached_text + text_bytes > self._max_cached_text_bytes):
            self._skipped += 1
            return False
        return True

    def _encoded_for(self, surface: str) -> Iterable[int]:
        existing = self._encoded.get(surface)
        if existing is not None:
            self._encode_hits += 1
            return existing
        self._encode_calls += 1
        result = self._encode(surface)
        if isinstance(result, (str, bytes)):
            return result  # Preserve original router TypeError.
        try:
            ids = tuple(islice(iter(result), self._max_token_ids + 1))
        except TypeError:
            return result  # Original router reports non-iterable encoder.
        # Never cache an invalid / over-budget stream. route_decision will
        # validate the exact IDs and raise its existing exception.
        if (len(ids) > self._max_token_ids or (surface and not ids)
                or any(type(i) is not int or i < 0 for i in ids)):
            return ids
        try:
            text_size = len(surface.encode("utf-8"))
        except (AttributeError, UnicodeEncodeError):
            return ids
        if self._may_store(len(ids), text_size):
            self._encoded[surface] = ids
            self._cached_ids += len(ids)
            self._cached_text += text_size
        return ids

    def _decoded_for(self, ids: list[int]) -> str:
        key = tuple(ids)
        existing = self._decoded.get(key)
        if existing is not None:
            self._decode_hits += 1
            return existing
        self._decode_calls += 1
        restored = self._decode(ids)
        # Cache only successful, exact original-byte reconstructions.
        # Mismatches, invalid Unicode, exceptions and invalid return types
        # continue to be evaluated on each call by the original router.
        if isinstance(restored, str):
            try:
                raw = restored.encode("utf-8")
            except UnicodeEncodeError:
                return restored
            if raw == self._original and self._may_store(len(key), len(raw)):
                self._decoded[key] = restored
                self._cached_ids += len(key)
                self._cached_text += len(raw)
        return restored

    def route(
        self, decision: CompoundDecision, *, protect_known_words: bool = True
    ) -> CompoundTokenRoute:
        """Route one of this same word's already computed lexical decisions."""
        if not isinstance(decision, CompoundDecision):
            raise TypeError("expected a CompoundDecision")
        if decision.word != self._word:
            raise ValueError("session is bound to a different source word")
        return route_decision(
            decision, self._encoded_for, self._decoded_for,
            protect_known_words=protect_known_words,
            max_token_ids=self._max_token_ids,
        )
