"""Opt-in compiled exact route evidence for multiple depth consumers (EXP023).

One full route_decision() does all codec work and original UTF-8 validation.
Every smaller-depth route is a *prefix replay* of that same frozen candidate
trace: no lexical rescan, codec callback, repeated candidate decode or mutable
cross-model cache. This is safe only for one immutable snapshot and unchanged
deterministic codec. Full-depth prevalidation can fail on a later candidate
that a low-depth direct call would never inspect; leave the direct API intact.
"""

from dataclasses import dataclass, replace

from .compound_snapshot import CompoundSnapshot
from .compound_routing import CompoundTokenRoute, route_decision


@dataclass(frozen=True)
class CompiledRouteDepths:
    """Visible immutable evidence for one word, one codec and requested depths.

    `full_route` preserves every checked candidate/ID/outcome; `routes`
    contains (depth, *exact direct-route-equivalent output*) pairs. Physical
    calls count the one initial full-depth route, not logical per-depth calls.
    """

    word: str
    depths: tuple[int, ...]
    full_route: CompoundTokenRoute
    routes: tuple[tuple[int, CompoundTokenRoute], ...]
    physical_encoder_calls: int
    physical_decoder_calls: int

    def route(self, depth: int) -> CompoundTokenRoute:
        """Return a previously built full public result without any callback."""
        if type(depth) is not int:
            raise TypeError("depth must be a plain integer")
        for recorded_depth, route in self.routes:
            if depth == recorded_depth:
                return route
        raise KeyError(f"uncompiled depth: {depth}")


def _replay_prefix(
    full: CompoundTokenRoute, decision
) -> CompoundTokenRoute:
    """Calculate original *logical* counters from the complete route trace.

    The original router's candidate outcomes depend only on previous
    alternatives in ranked order, so each shorter prefix has exactly the same
    outcomes as the corresponding initial full-route candidate prefix.
    """
    encoded = {full.word}
    encoder_calls = 1            # Original whole-word encoding always occurs.
    encoder_hits = 0
    decoder_calls = 1            # Original whole-word exactness check.
    candidate_rows = [full.candidates[0]]
    selected = full.whole_ids
    source = "whole"
    seen_surfaces = set()
    index = 1

    protected = full.protected_known_word
    if not protected:
        for analysis in decision.alternatives:
            if not analysis.is_compound:
                continue
            surfaces = tuple(piece.surface for piece in analysis.pieces)
            if surfaces in seen_surfaces:
                continue
            seen_surfaces.add(surfaces)
            if index >= len(full.candidates):
                raise AssertionError("full route missing a checked candidate")
            candidate = full.candidates[index]
            index += 1
            if candidate.analysis is not analysis or candidate.surfaces != surfaces:
                raise AssertionError("full route candidate identity/order changed")
            candidate_rows.append(candidate)
            for surface in surfaces:
                if surface in encoded:
                    encoder_hits += 1
                else:
                    encoded.add(surface)
                    encoder_calls += 1
            if candidate.outcome in ("accepted", "decode_mismatch", "decode_error"):
                decoder_calls += 1
            if candidate.outcome == "accepted":
                source = "compound"
                selected = candidate.ids
            elif candidate.outcome not in ("dominated", "decode_mismatch", "decode_error"):
                raise AssertionError("full route contains unsupported candidate outcome")

    reason = (
        "known_word_protected" if protected
        else "shorter_compound" if source == "compound"
        else "no_compound_candidate" if not seen_surfaces
        else "no_verified_savings"
    )
    return replace(
        full, decision=decision, ids=selected, source=source,
        candidates=tuple(candidate_rows),
        saved_tokens=len(full.whole_ids) - len(selected),
        reason=reason,
        encoder_calls=encoder_calls,
        encoder_cache_hits=encoder_hits,
        decoder_calls=decoder_calls,
    )


def compile_route_depths(
    snapshot: CompoundSnapshot,
    encode,
    decode,
    *,
    depths: tuple[int, ...] = (1, 3, 8, 16),
    protect_known_words: bool = True,
    max_token_ids: int = 65536,
) -> CompiledRouteDepths:
    """Compile one exact full-depth routing pass and materialize each prefix.

    `prepare_compound` performs lexical analysis once *before* this call.
    The original route_decision still performs ALL byte-exact decoder checks,
    candidate validation, protection rules and max-token-ID checks. Smaller
    routes replay those immutable outcomes and reconstruct per-call logical
    callback counters; no callbacks run when calling `plan.route(depth)`.

    A malformed higher-ranked candidate may reject compilation even if
    `route_decision` at a smaller depth would succeed. This is explicit
    fail-closed eager validation and not a drop-in replacement for direct
    one-shot routing. Nothing crosses codecs or input words.
    """
    if type(snapshot) is not CompoundSnapshot:
        raise TypeError("snapshot must be a prepared CompoundSnapshot")
    if (type(depths) is not tuple or not depths
            or any(type(depth) is not int or not 1 <= depth <= 16 for depth in depths)
            or tuple(sorted(set(depths))) != depths):
        raise ValueError("depths must be a nonempty ascending unique tuple in 1..16")
    if type(protect_known_words) is not bool:
        raise TypeError("protect_known_words must be boolean")
    # Original argument validation and encoder/decoder semantics are delegated
    # directly, including rejection of noncallable/invalid codec callbacks.
    full_decision = snapshot.decision_top_k(depths[-1])
    full_route = route_decision(
        full_decision, encode, decode,
        protect_known_words=protect_known_words,
        max_token_ids=max_token_ids,
    )
    routes = tuple(
        (depth, _replay_prefix(full_route, snapshot.decision_top_k(depth)))
        for depth in depths
    )
    # Invariant: replaying the complete rank must recover every public field.
    if routes[-1][1] != full_route:
        raise AssertionError("compiled deepest prefix differed from original route")
    return CompiledRouteDepths(
        word=snapshot.word,
        depths=depths,
        full_route=full_route,
        routes=routes,
        physical_encoder_calls=full_route.encoder_calls,
        physical_decoder_calls=full_route.decoder_calls,
    )
