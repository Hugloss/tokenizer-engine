"""Conservative, caller-reviewed context frames for sense evidence.

This is not a pretrained Swedish semantic model. The caller supplies and audits
all rules and senses. Phrase matches are one evidence family, not independent
proofs; conflicting rules abstain. Original text and compound bytes stay intact.
"""

from dataclasses import asdict, dataclass
import hashlib
import json
import math
from types import MappingProxyType
from typing import Iterable, Mapping

from .compounds import CompoundDecision
from .sense_fusion import TextSpan
from .sense_router import ContextDocument, EvidenceSignal
from .source_gaps import horizontal_word_gap


def _string(value: str, *, word: bool = False) -> str:
    if type(value) is not str or not value or value != value.strip() or len(value) > 256:
        raise ValueError("frame fields must be bounded, nonempty strings")
    try:
        value.encode("utf-8", errors="strict")
    except UnicodeEncodeError as exc:
        raise ValueError("invalid frame Unicode") from exc
    if any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError("control characters are forbidden")
    if word and not all(c.isalnum() or c == "_" for c in value):
        raise ValueError("frame word must be a single whole-word surface")
    return value


@dataclass(frozen=True, slots=True)
class ContextFrame:
    """An exact, reviewed contextual hypothesis, not a universal truth.

    before and after are ordered word anchors nearest the focus;
    at most max_gap unmentioned words may occur between anchors. Punctuation
    and line breaks break matching, as does a second occurrence of the same\n    focus word. Any cue_* is required in that local
    window; any block_* vetoes it. Compound lexemes, when specified, must
    match the safe reversible morphology (never guessed from surface text).
    """
    frame_id: str
    sense_id: str
    focus: str
    family: str
    provenance: str
    before: tuple[str, ...] = ()
    after: tuple[str, ...] = ()
    cue_before_any: tuple[str, ...] = ()
    cue_after_any: tuple[str, ...] = ()
    block_before_any: tuple[str, ...] = ()
    block_after_any: tuple[str, ...] = ()
    compound_lexemes: tuple[str, ...] = ()
    max_gap: int = 0
    cue_window: int = 8
    strength: float = 2.0


@dataclass(frozen=True, slots=True)
class FrameEvidence:
    document_sha256: str
    frames_sha256: str
    mention: TextSpan
    matched_frames: tuple[str, ...]
    matched_senses: tuple[str, ...]
    signals: tuple[EvidenceSignal, ...]
    reason: str  # no_match | conflicting_senses | matched

    @property
    def abstained(self) -> bool:
        return self.reason != "matched"


def _check_words(words: tuple[str, ...], *, limit: int) -> None:
    if not isinstance(words, tuple) or len(words) > limit:
        raise ValueError("frame tokens must be bounded tuples")
    for item in words:
        _string(item, word=True)


def _check_frame(frame: ContextFrame) -> None:
    if not isinstance(frame, ContextFrame):
        raise TypeError("expected ContextFrame")
    for value in (frame.frame_id, frame.sense_id, frame.family, frame.provenance):
        _string(value)
    _string(frame.focus, word=True)
    for value in (frame.before, frame.after):
        _check_words(value, limit=8)
    for value in (frame.cue_before_any, frame.cue_after_any,
                  frame.block_before_any, frame.block_after_any):
        _check_words(value, limit=16)
    _check_words(frame.compound_lexemes, limit=8)
    if frame.compound_lexemes and len(frame.compound_lexemes) < 2:
        raise ValueError("compound constraint requires at least two lexemes")
    if not (frame.before or frame.after or frame.cue_before_any or
            frame.cue_after_any or frame.compound_lexemes):
        raise ValueError("a focus word alone does not establish a sense")
    for positive, negative in ((frame.cue_before_any, frame.block_before_any),
                               (frame.cue_after_any, frame.block_after_any)):
        if set(positive) & set(negative):
            raise ValueError("the same cue cannot be required and blocked")
    if (type(frame.max_gap) is not int or not 0 <= frame.max_gap <= 3 or
            type(frame.cue_window) is not int or not 1 <= frame.cue_window <= 16 or
            type(frame.strength) not in (int, float) or
            not math.isfinite(frame.strength) or not 0 < frame.strength <= 3):
        raise ValueError("invalid frame bounds or evidence strength")


def _links(document: ContextDocument, start: int, end: int) -> bool:
    """Original word gaps must contain only horizontal source whitespace."""
    words = document.words
    for i in range(start, end):
        gap = document.text[words[i].end:words[i + 1].start]
        if not horizontal_word_gap(gap):
            return False
    return True


def _ordered(document: ContextDocument, focus_idx: int,
             anchors: tuple[str, ...], direction: int, gap: int,
             focus_casefold: str) -> bool:
    if not anchors:
        return True
    words = document.words
    n = len(words)
    tokens = anchors[::-1] if direction == -1 else anchors
    # Branch rather than greedy matching: repeated words can make the nearest
    # occurrence unsuitable even though a slightly further one is valid.
    candidates = {focus_idx}
    for expected in tokens:
        next_candidates = set()
        for cursor in candidates:
            for distance in range(1, gap + 2):
                index = cursor + distance * direction
                if not 0 <= index < n:
                    break
                if not _links(document, min(cursor, index), max(cursor, index)):
                    break
                # A nonzero max_gap must NEVER jump over another focus
                # occurrence. Check every skipped word, not just the anchor.
                intervening = (range(cursor + 1, index + 1) if direction > 0
                               else range(index, cursor))
                if any(words[k].surface.casefold() == focus_casefold
                       for k in intervening):
                    break
                if words[index].surface == expected:
                    next_candidates.add(index)
        candidates = next_candidates
        if not candidates:
            return False
    return True


def _window(document: ContextDocument, focus_idx: int,
            direction: int, limit: int, focus_casefold: str) -> frozenset[str]:
    words = document.words
    found: set[str] = set()
    position = focus_idx
    for _ in range(limit):
        next_position = position + direction
        if not 0 <= next_position < len(words):
            break
        if not _links(document, min(position, next_position), max(position, next_position)):
            break
        # The next same-form mention owns its own evidence; do not borrow
        # positive cues or blockers across it, even with other case.
        if words[next_position].surface.casefold() == focus_casefold:
            break
        found.add(words[next_position].surface)
        position = next_position
    return frozenset(found)


def _matches(frame: ContextFrame, document: ContextDocument,
             mention: TextSpan, focus_idx: int,
             compound: CompoundDecision | None) -> bool:
    if frame.focus != mention.surface:
        return False
    if frame.compound_lexemes:
        if (compound is None or compound.word != mention.surface or
                compound.abstained or compound.safe.word != mention.surface or
                not compound.safe.is_compound or
                not compound.safe.verify_round_trip() or
                tuple(piece.lexeme for piece in compound.safe.pieces) != frame.compound_lexemes):
            return False
    focus_casefold = mention.surface.casefold()
    if not (_ordered(document, focus_idx, frame.before, -1, frame.max_gap,
                     focus_casefold) and
            _ordered(document, focus_idx, frame.after, 1, frame.max_gap,
                     focus_casefold)):
        return False
    left = _window(document, focus_idx, -1, frame.cue_window, focus_casefold)
    right = _window(document, focus_idx, 1, frame.cue_window, focus_casefold)
    return (not frame.cue_before_any or bool(left.intersection(frame.cue_before_any))) and (
        not frame.cue_after_any or bool(right.intersection(frame.cue_after_any))) and (
        not left.intersection(frame.block_before_any)) and (
        not right.intersection(frame.block_after_any))


class ContextFrameIndex:
    """Immutable indexed source of independently authored, auditable frames."""

    __slots__ = ("frames", "by_focus", "source_sha256", "_sealed")

    def __setattr__(self, name: str, value: object) -> None:
        if getattr(self, "_sealed", False):
            raise AttributeError("ContextFrameIndex is immutable")
        object.__setattr__(self, name, value)

    def __init__(self, frames: Iterable[ContextFrame]):
        entries = tuple(frames)
        if not entries or len(entries) > 4096:
            raise ValueError("frame inventory must contain 1..4096 entries")
        ids: set[str] = set()
        by_focus: dict[str, list[ContextFrame]] = {}
        for frame in entries:
            _check_frame(frame)
            if frame.frame_id in ids:
                raise ValueError("duplicate frame ID")
            ids.add(frame.frame_id)
            by_focus.setdefault(frame.focus, []).append(frame)
        self.frames = tuple(sorted(entries, key=lambda x: x.frame_id))
        self.by_focus: Mapping[str, tuple[ContextFrame, ...]] = MappingProxyType({
            focus: tuple(sorted(group, key=lambda x: x.frame_id))
            for focus, group in sorted(by_focus.items())
        })
        raw = json.dumps([asdict(f) for f in self.frames], sort_keys=True,
                         ensure_ascii=False, separators=(",", ":"),
                         allow_nan=False).encode("utf-8")
        self.source_sha256 = hashlib.sha256(raw).hexdigest()
        self._sealed = True

    def match(self, document: ContextDocument, mention: TextSpan, *,
              compound: CompoundDecision | None = None) -> FrameEvidence:
        """Bind reviewed lexical/idiom/compound evidence to an exact mention.

        Contradictory matched senses yield no signals. Repeated rules from a
        family produce only its strongest signal, not invented consensus.
        """
        if not isinstance(document, ContextDocument):
            raise TypeError("expected ContextDocument")
        focus_idx = document.require_mention(mention)
        if compound is not None and (not isinstance(compound, CompoundDecision) or
                                     compound.word != mention.surface):
            raise ValueError("compound evidence belongs to a different word")
        hits = tuple(f for f in self.by_focus.get(mention.surface, ())
                     if _matches(f, document, mention, focus_idx, compound))
        senses = tuple(sorted({f.sense_id for f in hits}))
        if not hits:
            reason = "no_match"
            signals = ()
        elif len(senses) != 1:
            reason = "conflicting_senses"
            signals = ()
        else:
            reason = "matched"
            family_best: dict[str, ContextFrame] = {}
            for f in hits:
                previous = family_best.get(f.family)
                if previous is None or (-f.strength, f.frame_id) < (-previous.strength, previous.frame_id):
                    family_best[f.family] = f
            signals = tuple(EvidenceSignal(f.sense_id, f.frame_id, f.family,
                                           f.strength, f.provenance)
                            for f in sorted(family_best.values(), key=lambda x: x.family))
        return FrameEvidence(document.sha256, self.source_sha256, mention,
                             tuple(f.frame_id for f in hits), senses, signals, reason)
