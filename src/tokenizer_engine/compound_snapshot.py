"""Immutable lexical snapshots: derive compound alternatives once, reuse everywhere.

This opt-in standard-library module preserves historical EXP008–014 ranking.
It does NOT infer a word sense, calibrate frequencies, train a tokenizer, or
make the older finite-beam floating-point DP mathematically exact.
"""

from dataclasses import dataclass, replace
import hashlib

from .compounds import CompoundAnalysis, CompoundDecision, CompoundTokenizer


def _check_top_k(top_k: int) -> None:
    if type(top_k) is not int or not 1 <= top_k <= 16:
        raise ValueError("top_k must be in 1..16")


@dataclass(frozen=True)
class CompoundSnapshot:
    """Full-width lexical evidence, materialized once for downstream consumers.

    The decision is exactly the original tokenizer's 16-candidate decision.
    Slices use the same ranking, avoiding repeated source trie and DP scans.
    Never treat a word hash as proof of lexical identity or corpus rights.
    """

    word: str
    word_sha256: str
    decision: CompoundDecision
    analyses: tuple[CompoundAnalysis, ...]

    def analysis_top_k(self, top_k: int = 1) -> tuple[CompoundAnalysis, ...]:
        """Immutable prefix of one frozen full-width ranking."""
        _check_top_k(top_k)
        return self.analyses[:top_k]

    def decision_top_k(self, top_k: int = 3) -> CompoundDecision:
        """Return historical safe/abstention semantics with a sliced ranking.

        No lexical work is done. All original hypotheses remain accessible on
        this snapshot and are not overwritten or cached in global process state.
        """
        _check_top_k(top_k)
        return replace(self.decision, alternatives=self.analyses[:top_k])


def prepare_compound(tokenizer: CompoundTokenizer, word: str) -> CompoundSnapshot:
    """Call the original `decide` exactly once and retain every analysis.

    Uses top_k=16 deliberately: replacing it with a narrower DP can change
    tied hypotheses on highly ambiguous repeated-character inputs. Consumers
    can then request any 1..16 prefix without rescanning or reranking.
    """
    if not isinstance(tokenizer, CompoundTokenizer):
        raise TypeError("tokenizer must be a CompoundTokenizer")
    if type(word) is not str:
        raise TypeError("word must be a string")
    try:
        raw = word.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("word must contain valid Unicode scalars") from exc
    decision = tokenizer.decide(word, top_k=16)
    if decision.word != word:
        raise ValueError("tokenizer returned a mismatched decision")
    analyses = decision.alternatives
    if not analyses or any(a.word != word or not a.verify_round_trip() for a in analyses):
        raise ValueError("invalid reversible lexical evidence")
    if not decision.safe.verify_round_trip():
        raise ValueError("invalid safe lexical fallback")
    return CompoundSnapshot(
        word=word,
        word_sha256=hashlib.sha256(raw).hexdigest(),
        decision=decision,
        analyses=analyses,
    )
