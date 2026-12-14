"""Opt-in reuse of complete codec routing across repeated streaming batch words.

EXP043 composes the already merged EXP033 single-scan lexical batch with
EXP023 full-depth compiled routing. It never rescans lexicons, invokes
codecs on replay, changes any historical ranking/decoder safeguards,
or shares cache state across distinct codecs or requests.
"""

from bisect import bisect_left
from dataclasses import dataclass

from .compiled_route_depths import CompiledRouteDepths, compile_route_depths
from .compound_routing import CompoundTokenRoute
from .streaming_batch import PreparedStreamingBatch


@dataclass(frozen=True)
class CompiledStreamingRouteBatch:
    """Immutable original-order routing views for one exact codec version.

    The caller owns the prepared lexical batch and ensures the encoder and
    decoder used during compilation were unchanged, deterministic and
    mutually byte-reversible. No live codec objects or mutable global
    state are retained. The original full-depth eager-validation caveat
    still applies, exactly as with compile_route_depths().
    """

    prepared: PreparedStreamingBatch
    unique_plans: tuple[CompiledRouteDepths, ...]
    depths: tuple[int, ...]
    physical_encoder_calls: int
    physical_decoder_calls: int

    def __post_init__(self):
        if (type(self.prepared) is not PreparedStreamingBatch
                or type(self.unique_plans) is not tuple
                or len(self.unique_plans) != self.prepared.unique_count
                or type(self.depths) is not tuple
                or any(type(plan) is not CompiledRouteDepths
                       or plan.word != word
                       or plan.depths != self.depths
                       for plan, word in zip(
                           self.unique_plans, self.prepared.unique_words))
                or type(self.physical_encoder_calls) is not int
                or type(self.physical_decoder_calls) is not int
                or self.physical_encoder_calls != sum(
                    plan.physical_encoder_calls for plan in self.unique_plans)
                or self.physical_decoder_calls != sum(
                    plan.physical_decoder_calls for plan in self.unique_plans)):
            raise ValueError("inconsistent prepared route batch")

    @property
    def occurrence_count(self) -> int:
        return self.prepared.occurrence_count

    @property
    def unique_count(self) -> int:
        return self.prepared.unique_count

    @property
    def reused_occurrence_count(self) -> int:
        return self.prepared.reused_occurrence_count

    def route_at(self, position: int, depth: int) -> CompoundTokenRoute:
        """Return the exact cached public route for an original occurrence."""
        if (type(position) is not int
                or not 0 <= position < self.occurrence_count):
            raise IndexError("route occurrence index out of range")
        unique_position = self.prepared.occurrence_indices[position]
        return self.unique_plans[unique_position].route(depth)

    def route_for_word(self, word: str, depth: int) -> CompoundTokenRoute:
        """Return a prepared exact-surface word route in O(log unique_count)."""
        if type(word) is not str:
            raise TypeError("word must be a plain string")
        index = bisect_left(self.prepared.unique_words, word)
        if (index >= self.unique_count
                or self.prepared.unique_words[index] != word):
            raise KeyError(word)
        return self.unique_plans[index].route(depth)


def compile_streaming_route_batch(
    prepared: PreparedStreamingBatch,
    encode,
    decode,
    *,
    depths: tuple[int, ...] = (1, 3, 8, 16),
    protect_known_words: bool = True,
    max_token_ids: int = 65536,
) -> CompiledStreamingRouteBatch:
    """Compile real codec calls once per distinct already-analyzed word.

    Each unique snapshot is given to the existing public
    compile_route_depths(). Every resulting route, error, accepted
    candidate and logical callback count is inherited unchanged.
    Explicitly validate arguments even for empty batches.
    """
    if type(prepared) is not PreparedStreamingBatch:
        raise TypeError("expected PreparedStreamingBatch")
    if (type(depths) is not tuple or not depths
            or any(type(depth) is not int or not 1 <= depth <= 16
                   for depth in depths)
            or tuple(sorted(set(depths))) != depths):
        raise ValueError("depths must be nonempty ascending unique 1..16")
    if type(protect_known_words) is not bool:
        raise TypeError("protect_known_words must be boolean")
    if type(max_token_ids) is not int or not 1 <= max_token_ids <= 1_000_000:
        raise ValueError("max_token_ids must be in 1..1000000")
    if not callable(encode) or not callable(decode):
        raise TypeError("encode and decode must be callable")

    plans = tuple(
        compile_route_depths(
            result.snapshot, encode, decode,
            depths=depths,
            protect_known_words=protect_known_words,
            max_token_ids=max_token_ids,
        )
        for result in prepared.unique_prepared
    )
    return CompiledStreamingRouteBatch(
        prepared=prepared,
        unique_plans=plans,
        depths=depths,
        physical_encoder_calls=sum(p.physical_encoder_calls for p in plans),
        physical_decoder_calls=sum(p.physical_decoder_calls for p in plans),
    )
