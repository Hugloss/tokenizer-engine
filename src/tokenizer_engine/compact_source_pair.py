"""EXP045 — exact cross-document Jaccard source-intersection reuse.

Explicit, immutable source-pair evidence for repeated comparisons. This
does not authenticate publisher data, infer word senses or modify any
existing default single-comparison API.
"""
from dataclasses import dataclass

from .compact_context import (
    CompactMentionEvidence,
    CompiledCompactContextSource,
    _features_with_whole_jaccard,
)
from .context_features import ContextPairFeatures


@dataclass(frozen=True, slots=True)
class CompiledCompactSourcePair:
    """Expose the exact source identities and shared document vocabulary.

    `common_vocabulary` is a public immutable intersection of the two
    original source vocabularies, compiled once for many mention pairs.
    A matching source SHA256 alone does NOT authorize this object:
    all pair comparisons are checked by Python object identity.
    """
    left_source: CompiledCompactContextSource
    right_source: CompiledCompactContextSource
    common_vocabulary: frozenset[str]

    @property
    def common_type_count(self) -> int:
        return len(self.common_vocabulary)

    def compare(
        self,
        left: CompactMentionEvidence,
        right: CompactMentionEvidence,
    ) -> ContextPairFeatures:
        """Return exactly the original nine named pair features.

        Accept either registered source orientation, but never a foreign or
        separately compiled source instance with an identical digest.
        """
        if (type(left) is not CompactMentionEvidence
                or type(right) is not CompactMentionEvidence):
            raise TypeError("paired comparison requires compact mention snapshots")
        if not (
            (left.source is self.left_source and right.source is self.right_source)
            or (left.source is self.right_source and right.source is self.left_source)
        ):
            raise ValueError("compact mentions do not belong to this source pair")

        av, bv = left.source.vocabulary, right.source.vocabulary
        am, bm = left.missing_full_types, right.missing_full_types
        # These must be true for compiler-produced evidence. Reject explicit
        # external forgery rather than reporting an invalid Jaccard fraction.
        if not am <= av or not bm <= bv:
            raise ValueError("missing vocabulary must be a subset of its source")

        intersection = (
            len(self.common_vocabulary)
            - len(am & bv)
            - len(bm & av)
            + len(am & bm)
        )
        union = (len(av) - len(am)) + (len(bv) - len(bm)) - intersection
        if not 0 <= intersection <= min(len(av)-len(am), len(bv)-len(bm)):
            raise ValueError("compiled pair intersection is inconsistent")
        if union < intersection:
            raise ValueError("compiled pair union is inconsistent")

        whole = intersection / union if union else 0.0
        return _features_with_whole_jaccard(left, right, whole)


def compile_compact_source_pair(
    left: CompiledCompactContextSource,
    right: CompiledCompactContextSource,
) -> CompiledCompactSourcePair:
    """Compile the exact common vocabulary once from two unchanged sources."""
    if (type(left) is not CompiledCompactContextSource
            or type(right) is not CompiledCompactContextSource):
        raise TypeError("expected two compiled compact context sources")
    return CompiledCompactSourcePair(
        left_source=left,
        right_source=right,
        common_vocabulary=frozenset(left.vocabulary & right.vocabulary),
    )
