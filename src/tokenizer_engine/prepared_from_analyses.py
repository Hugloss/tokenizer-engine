"""Construct an original conservative snapshot from already-ranked source evidence.

Task-neutral, standard-library only. The caller must pass the complete
original 16-beam ranked analyses from a trusted source analyzer. Validation
proves local UTF-8/word structure, not the provenance of external evidence.
No lexicon/source traversal, global cache, model import or codec callback.
"""

import hashlib
import math

from .compounds import (
    CompoundAnalysis, CompoundDecision, CompoundPiece, CompoundTokenizer,
)
from .compound_snapshot import CompoundSnapshot


def compile_compound_snapshot_from_analyses(
    tokenizer: CompoundTokenizer,
    word: str,
    analyses: tuple[CompoundAnalysis, ...],
) -> CompoundSnapshot:
    """Reuse complete original 16-beam analyses for a conservative snapshot.

    Preserve the original decide() whole-word collision, suggested ranking,
    protected safe alternative, exact floating score, Unicode and UTF-8
    byte boundaries. This does not independently prove whether the supplied
    analyses are genuinely from tokenizer: callers must trust their source
    and request original full-width rankings.
    """
    if not isinstance(tokenizer, CompoundTokenizer):
        raise TypeError("expected CompoundTokenizer")
    if type(word) is not str:
        raise TypeError("word must be a plain string")
    if (type(analyses) is not tuple or not analyses or len(analyses) > 16
            or any(type(a) is not CompoundAnalysis or a.word != word
                   or not a.verify_round_trip() for a in analyses)):
        raise ValueError("invalid original full-width lexical evidence")
    try:
        raw = word.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("word must contain valid Unicode scalars") from exc

    suggested = analyses[0]
    frequency = tokenizer._whole_weights.get(word)
    whole = None
    if frequency is not None:
        whole = CompoundAnalysis(
            word, (CompoundPiece(word, word, 0, len(word), 0, len(raw)),),
            math.log1p(frequency) + tokenizer.whole_bonus,
            "recognized",
        )
    compound = next((candidate for candidate in analyses
                     if candidate.is_compound), None)
    clash = whole is not None and compound is not None
    decision = CompoundDecision(
        word=word,
        safe=whole if clash else suggested,
        suggested=suggested,
        alternatives=analyses,
        whole_word=whole,
        competing_compound=compound if clash else None,
        abstained=clash,
        reason="whole_word_vs_compound" if clash else "none",
    )
    if not decision.safe.verify_round_trip():
        raise ValueError("invalid safe lexical fallback")
    return CompoundSnapshot(
        word=word,
        word_sha256=hashlib.sha256(raw).hexdigest(),
        decision=decision,
        analyses=analyses,
    )
