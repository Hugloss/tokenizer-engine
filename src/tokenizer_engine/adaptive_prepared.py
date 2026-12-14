"""Prepared adaptive compound evidence: one lexical scan, many consumers.

The existing CompoundSnapshot and CompoundDecision APIs are retained
byte-for-byte. This adapter exposes the selected adaptive strategy and
already-scanned source edge count alongside full immutable lexical evidence.
It neither trains models nor rescans any lexical source after preparation.
"""

from dataclasses import dataclass

from .adaptive_compounds import AdaptiveAnalysisEvidence, AdaptiveCompoundTokenizer
from .compound_snapshot import CompoundSnapshot
from .compounds import CompoundAnalysis, CompoundDecision
from .prepared_from_analyses import compile_compound_snapshot_from_analyses


@dataclass(frozen=True)
class PreparedAdaptiveCompound:
    """One exact original-style snapshot with its retained adaptive evidence.

    The nested snapshot is accepted directly by compile_route_depths.
    Slicing never calls _edges, the scorer, or a codec again.
    """

    evidence: AdaptiveAnalysisEvidence
    snapshot: CompoundSnapshot

    def __post_init__(self):
        if (type(self.evidence) is not AdaptiveAnalysisEvidence
                or type(self.snapshot) is not CompoundSnapshot
                or self.snapshot.word != self.evidence.word
                or self.snapshot.analyses != self.evidence.analyses
                or self.evidence.top_k != 16):
            raise ValueError("inconsistent prepared adaptive evidence")

    @property
    def word(self) -> str:
        return self.snapshot.word

    @property
    def strategy(self) -> str:
        return self.evidence.strategy

    @property
    def source_edge_count(self) -> int:
        return self.evidence.source_edge_count

    def analysis_top_k(self, top_k: int = 1) -> tuple[CompoundAnalysis, ...]:
        """Get immutable full-width ranking prefix without lexical rescanning."""
        return self.snapshot.analysis_top_k(top_k)

    def decision_top_k(self, top_k: int = 3) -> CompoundDecision:
        """Get conservative decision prefix without lexical rescanning."""
        return self.snapshot.decision_top_k(top_k)


def prepare_adaptive_compound(
    tokenizer: AdaptiveCompoundTokenizer, word: str,
) -> PreparedAdaptiveCompound:
    """Prepare a full 16-beam decision once with public source-work evidence.

    This explicit multi-consumer API performs the same one original lexical
    traversal as a normal analyze_with_evidence(top_k=16), then builds the
    original conservative abstention result using only the already compiled
    analyses and tokenizer's immutable construction-time whole-word weights.
    No extra _edges, analyze, decide or prepare_compound call is permitted.
    """
    if not isinstance(tokenizer, AdaptiveCompoundTokenizer):
        raise TypeError("expected AdaptiveCompoundTokenizer")
    if type(word) is not str:
        raise TypeError("word must be a plain string")
    evidence = tokenizer.analyze_with_evidence(word, top_k=16)
    # Reuse the same source-independent snapshot factory as EXP031's
    # streaming adapter; no second trie walk or duplicate decision logic.
    snapshot = compile_compound_snapshot_from_analyses(
        tokenizer, word, evidence.analyses,
    )
    return PreparedAdaptiveCompound(evidence=evidence, snapshot=snapshot)
