"""EXP049 optional source-pair-projected missing vocabulary evidence.

A source-pair snapshot is explicit, caller-owned, and source-object-scoped.
Only the small excluded lexeme-type evidence is projected once per mention.
There is no full-token materialization, global cache, model or word-sense
inference and the existing EXP045 source-pair API remains unchanged.
"""
from dataclasses import dataclass

from tokenizer_engine.compact_context import (
    CompactMentionEvidence,
    CompiledCompactContextSource,
    _features_with_whole_jaccard,
)
from tokenizer_engine.compact_source_pair import (
    CompiledCompactSourcePair, compile_compact_source_pair,
)
from tokenizer_engine.context_features import ContextPairFeatures


@dataclass(frozen=True, slots=True)
class BoundCompactMention:
    """Immutable original mention plus its exact source-pair projection.

    `missing_shared_types` contains only lexeme types missing from the
    mention's full context that were in the intersection of both
    original document vocabularies. It is not a trained semantic feature.
    """

    pair: "ProjectedCompactSourcePair"
    evidence: CompactMentionEvidence
    missing_shared_types: frozenset[str]

    def __post_init__(self) -> None:
        # Validate externally constructed frozen snapshots ONCE, never on
        # each repeated comparison. They must be exact source projections.
        if (type(self.pair) is not ProjectedCompactSourcePair
                or type(self.evidence) is not CompactMentionEvidence
                or type(self.missing_shared_types) is not frozenset):
            raise TypeError("invalid projected mention fields")
        source = self.evidence.source
        if source is not self.pair.left_source and source is not self.pair.right_source:
            raise ValueError("projected mention source is not registered")
        if not self.evidence.missing_full_types <= source.vocabulary:
            raise ValueError("excluded lexemes do not belong to original source")
        if self.missing_shared_types != (
                self.evidence.missing_full_types & self.pair.common_vocabulary):
            raise ValueError("projected lexemes disagree with original missing types")


@dataclass(frozen=True, slots=True)
class ProjectedCompactSourcePair:
    """Visible reusable projection of one EXP045 exact source-pair snapshot."""

    compiled: CompiledCompactSourcePair

    @property
    def left_source(self) -> CompiledCompactContextSource:
        return self.compiled.left_source

    @property
    def right_source(self) -> CompiledCompactContextSource:
        return self.compiled.right_source

    @property
    def common_vocabulary(self) -> frozenset[str]:
        return self.compiled.common_vocabulary

    def bind(self, mention: CompactMentionEvidence) -> BoundCompactMention:
        """Project one frozen mention's exclusions ONCE for repeated comparisons."""
        if type(mention) is not CompactMentionEvidence:
            raise TypeError("expected an EXP042 CompactMentionEvidence")
        source = mention.source
        if source is not self.left_source and source is not self.right_source:
            raise ValueError("mention belongs to a different source instance")
        if not mention.missing_full_types <= source.vocabulary:
            raise ValueError("missing vocabulary must be source-owned")
        return BoundCompactMention(
            pair=self,
            evidence=mention,
            missing_shared_types=frozenset(
                mention.missing_full_types & self.common_vocabulary
            ),
        )

    def compare(
        self, left: BoundCompactMention, right: BoundCompactMention
    ) -> ContextPairFeatures:
        """Exactly the original nine features from a pair of bound contexts."""
        if type(left) is not BoundCompactMention or type(right) is not BoundCompactMention:
            raise TypeError("comparison requires two explicitly bound mentions")
        if left.pair is not self or right.pair is not self:
            raise ValueError("bound mention belongs to a different source pair")

        a, b = left.evidence, right.evidence
        if not (
            (a.source is self.left_source and b.source is self.right_source)
            or (a.source is self.right_source and b.source is self.left_source)
        ):
            raise ValueError("both bound mentions must match the source-pair orientation")
        # No source-vocabulary set intersection or Python iteration over
        # whole source word spans occurs here; both P sets were compiled
        # at bind() and already intersect the exact common vocabulary.
        intersection = len(self.common_vocabulary) - len(
            left.missing_shared_types | right.missing_shared_types
        )
        asize = len(a.source.vocabulary) - len(a.missing_full_types)
        bsize = len(b.source.vocabulary) - len(b.missing_full_types)
        union = asize + bsize - intersection
        if intersection < 0 or intersection > min(asize, bsize) or union < intersection:
            raise ValueError("projected source-pair cardinalities inconsistent")
        whole = intersection / union if union else 0.0
        return _features_with_whole_jaccard(a, b, whole)


def compile_projected_compact_source_pair(
    left: CompiledCompactContextSource,
    right: CompiledCompactContextSource,
) -> ProjectedCompactSourcePair:
    """Reuse the original exact source-pair compiler, without duplicating it."""
    return ProjectedCompactSourcePair(
        compiled=compile_compact_source_pair(left, right)
    )
