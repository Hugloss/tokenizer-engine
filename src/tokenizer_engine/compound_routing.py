"""Marker-free, bounded, decoded-byte-verified routing across lexical analyses.

This module does not train a tokenizer, normalize text or assign word senses.
The caller supplies a deterministic, context-free encode(text)->IDs and
decode(IDs)->text pair. Such encoders are not automatically causal LMs.
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from itertools import islice
from typing import TypeAlias

from .compounds import CompoundAnalysis, CompoundDecision, CompoundTokenizer

TokenIDs: TypeAlias = tuple[int, ...]


@dataclass(frozen=True)
class CompoundTokenCandidate:
    """Auditable candidate; exact is None when decoding was unnecessary."""

    analysis: CompoundAnalysis | None   # None denotes whole-word baseline
    surfaces: tuple[str, ...]
    ids: TokenIDs
    exact: bool | None
    outcome: str  # whole | dominated | accepted | decode_mismatch | decode_error


@dataclass(frozen=True)
class CompoundTokenRoute:
    """Chosen ID stream; the ordinary decoder needs no other fields."""

    decision: CompoundDecision  # original complete lexical evidence for downstream reuse
    word: str
    ids: TokenIDs
    source: str                        # whole or compound
    whole_ids: TokenIDs
    candidates: tuple[CompoundTokenCandidate, ...]
    saved_tokens: int
    protected_known_word: bool
    lexical_collision: bool
    reason: str
    encoder_calls: int
    encoder_cache_hits: int
    decoder_calls: int


def route_decision(
    decision: CompoundDecision,
    encode: Callable[[str], Iterable[int]],
    decode: Callable[[list[int]], str],
    *,
    protect_known_words: bool = True,
    max_token_ids: int = 65536,
) -> CompoundTokenRoute:
    """Use an already computed lexical decision; never rerun the splitter.

    Compare standard whole-word IDs with each bounded recognized compound in
    decision.alternatives. Candidate surfaces are independently encoded and
    their IDs concatenated. Shorter streams are accepted only if the ordinary
    decoder returns the identical original UTF-8 bytes. Whole-word wins ties.
    This is optimal only within supplied analyses, NOT all segmentations.

    Known complete lexicon forms are protected by default. Some genuine known
    compounds therefore remain unsplit. Per-call surface caching requires a
    deterministic encode(text) callback; no cache is shared across documents.
    """
    if not isinstance(decision, CompoundDecision):
        raise TypeError("expected a CompoundDecision")
    if type(protect_known_words) is not bool:
        raise TypeError("protect_known_words must be bool")
    if type(max_token_ids) is not int or not 1 <= max_token_ids <= 1_000_000:
        raise ValueError("max_token_ids must be in 1..1000000")
    if not callable(encode) or not callable(decode):
        raise TypeError("encode and decode must be callable")
    word = decision.word
    try:
        original = word.encode("utf-8")
    except (AttributeError, UnicodeEncodeError) as exc:
        raise ValueError("decision word must be valid UTF-8 text") from exc

    encoded: dict[str, TokenIDs] = {}
    encoder_calls = cache_hits = decoder_calls = 0

    def ids_for(surface: str) -> TokenIDs:
        nonlocal encoder_calls, cache_hits
        if surface in encoded:
            cache_hits += 1
            return encoded[surface]
        result = encode(surface)
        if isinstance(result, (str, bytes)):
            raise TypeError("encoder returned characters, not integer IDs")
        try:
            ids = tuple(islice(iter(result), max_token_ids + 1))
        except TypeError as exc:
            raise TypeError("encoder must return iterable integer IDs") from exc
        if any(type(token_id) is not int or token_id < 0 for token_id in ids):
            raise ValueError("encoder returned a non-integer/negative token ID")
        if surface and not ids:
            raise ValueError("nonempty text encoded to an empty ID stream")
        if len(ids) > max_token_ids:
            raise ValueError("encoder exceeded token budget")
        encoder_calls += 1
        encoded[surface] = ids
        return ids

    def decode_exact(ids: TokenIDs) -> bool:
        nonlocal decoder_calls
        decoder_calls += 1
        restored = decode(list(ids))
        if not isinstance(restored, str):
            raise TypeError("decoder must return a string")
        try:
            return restored.encode("utf-8") == original
        except UnicodeEncodeError:
            return False

    whole = ids_for(word)
    if not decode_exact(whole):
        raise ValueError("whole-word encoding cannot reconstruct original UTF-8 bytes")
    candidates = [CompoundTokenCandidate(None, (word,), whole, True, "whole")]
    best = whole
    source = "whole"
    seen_surfaces: set[tuple[str, ...]] = set()
    known = decision.whole_word is not None
    protected = protect_known_words and known
    if not protected:
        for analysis in decision.alternatives:
            if not isinstance(analysis, CompoundAnalysis) or analysis.word != word:
                raise ValueError("invalid or mismatched lexical alternative")
            if not analysis.is_compound:
                continue
            if not analysis.verify_round_trip():
                raise ValueError("lexical alternative is not byte-exact")
            surfaces = tuple(piece.surface for piece in analysis.pieces)
            if surfaces in seen_surfaces:
                continue  # preserve first/highest-scoring lexical identity
            seen_surfaces.add(surfaces)
            parts = [ids_for(surface) for surface in surfaces]
            combined = tuple(token_id for part in parts for token_id in part)
            if len(combined) > max_token_ids:
                raise ValueError("concatenated ID stream exceeds token budget")
            if len(combined) >= len(best):
                candidates.append(CompoundTokenCandidate(analysis, surfaces, combined, None, "dominated"))
                continue
            try:
                exact = decode_exact(combined)
            except (ValueError, UnicodeError):
                candidates.append(CompoundTokenCandidate(analysis, surfaces, combined, False, "decode_error"))
                continue
            if not exact:
                candidates.append(CompoundTokenCandidate(analysis, surfaces, combined, False, "decode_mismatch"))
                continue
            candidates.append(CompoundTokenCandidate(analysis, surfaces, combined, True, "accepted"))
            best, source = combined, "compound"

    if protected:
        reason = "known_word_protected"
    elif source == "compound":
        reason = "shorter_compound"
    elif not seen_surfaces:
        reason = "no_compound_candidate"
    else:
        reason = "no_verified_savings"
    return CompoundTokenRoute(
        decision=decision, word=word, ids=best, source=source, whole_ids=whole,
        candidates=tuple(candidates), saved_tokens=len(whole) - len(best),
        protected_known_word=protected, lexical_collision=decision.abstained,
        reason=reason, encoder_calls=encoder_calls,
        encoder_cache_hits=cache_hits, decoder_calls=decoder_calls,
    )


def route_word(
    word: str,
    splitter: CompoundTokenizer,
    encode: Callable[[str], Iterable[int]],
    decode: Callable[[list[int]], str],
    *,
    top_k: int = 8,
    protect_known_words: bool = True,
    max_token_ids: int = 65536,
) -> CompoundTokenRoute:
    """Convenience wrapper: exactly one morphological decision per word."""
    if not isinstance(splitter, CompoundTokenizer):
        raise TypeError("splitter must be a CompoundTokenizer")
    decision = splitter.decide(word, top_k=top_k)
    return route_decision(decision, encode, decode,
                          protect_known_words=protect_known_words,
                          max_token_ids=max_token_ids)
