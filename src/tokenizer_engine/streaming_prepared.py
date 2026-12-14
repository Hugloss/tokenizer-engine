"""Full conservative streaming compound decisions without a second scan.

Task-neutral, standard-library only. Retains the original CompoundSnapshot
API plus immutable single-scan source-work diagnostics. The frozen original
ranked analyses are compiled once and never trigger a second trie walk.
"""

from dataclasses import dataclass

from .compound_snapshot import CompoundSnapshot
from .compounds import CompoundAnalysis, CompoundDecision
from .prepared_from_analyses import compile_compound_snapshot_from_analyses
from .streaming_compounds import StreamingAnalysisEvidence, StreamingCompoundTokenizer


@dataclass(frozen=True)
class PreparedStreamingCompound:
    """Complete original snapshot and public one-scan streaming diagnostics."""

    evidence: StreamingAnalysisEvidence
    snapshot: CompoundSnapshot

    def __post_init__(self):
        if (type(self.evidence) is not StreamingAnalysisEvidence
                or type(self.snapshot) is not CompoundSnapshot
                or self.snapshot.word != self.evidence.word
                or self.snapshot.analyses != self.evidence.analyses
                or self.evidence.top_k != 16):
            raise ValueError("inconsistent prepared streaming evidence")

    @property
    def word(self) -> str:
        return self.snapshot.word

    @property
    def source_edge_count(self) -> int:
        return self.evidence.source_edge_count

    @property
    def promoted_state_count(self) -> int:
        return self.evidence.promoted_state_count

    @property
    def scanned_positions(self) -> int:
        return self.evidence.scanned_positions

    def analysis_top_k(self, top_k: int = 1) -> tuple[CompoundAnalysis, ...]:
        """Get immutable full-width ranking prefix without lexical rescanning."""
        return self.snapshot.analysis_top_k(top_k)

    def decision_top_k(self, top_k: int = 3) -> CompoundDecision:
        """Get original conservative decision prefix without lexical rescanning."""
        return self.snapshot.decision_top_k(top_k)


def prepare_streaming_compound(
    tokenizer: StreamingCompoundTokenizer, word: str,
) -> PreparedStreamingCompound:
    """Compile full 16-beam conservative decision from one lexical traversal.

    No repeated analyze(), decide(), prepare_compound(), _edges(), codec
    callback, model or external source read. Callers with only one shallow
    request should still prefer the original one-shot public APIs.
    """
    if not isinstance(tokenizer, StreamingCompoundTokenizer):
        raise TypeError("expected StreamingCompoundTokenizer")
    if type(word) is not str:
        raise TypeError("word must be a plain string")
    evidence = tokenizer.analyze_with_evidence(word, top_k=16)
    snapshot = compile_compound_snapshot_from_analyses(
        tokenizer, word, evidence.analyses,
    )
    return PreparedStreamingCompound(evidence=evidence, snapshot=snapshot)
