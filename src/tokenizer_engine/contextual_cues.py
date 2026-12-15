"""Opt-in reviewed, per-occurrence contextual cue extraction (EXP050).

This is a task-neutral *evidence provider*, NOT a learned word-sense model,
Swedish lexicon, synonym generator, named-entity parser or morphology oracle.
Callers must supply their own reviewed, rights-cleared cue declarations.
Existing WSD001 route_evidence performs conservative independent-family
fusion and abstention; no default behavior, source text or codec changes.
"""

from bisect import bisect_left
from dataclasses import asdict, dataclass
import hashlib
import json
import math
from typing import Iterable

from .sense_fusion import SenseCandidate, TextSpan
from .sense_router import ContextDocument, EvidenceSignal, RoutedDecision, route_evidence

_BARRIERS = frozenset(".,;!?:")
# Deliberate same-line *source* boundary. A punctuation list alone
# incorrectly lets reviewed cues cross slash/quotes/dashes and paragraph
# separators. Keep horizontal Unicode whitespace (including NBSP and tab),
# but never cross Unicode NEL/LINE/PARAGRAPH or ASCII vertical controls.
_VERTICAL_SEPARATORS = frozenset("\r\n\v\f\x85\u2028\u2029")


def _same_line_gap(gap: str) -> bool:
    """Only original same-line horizontal whitespace joins cue words."""
    return bool(gap) and all(
        char.isspace() and char not in _VERTICAL_SEPARATORS
        for char in gap
    )

_DIRECTIONS = frozenset(("before", "after"))
_MODES = frozenset(("exact", "suffix"))


def _word(value: str, *, name: str) -> str:
    if (type(value) is not str or not value
            or not all(c.isalnum() or c == "_" for c in value)):
        raise ValueError(f"{name} must be a nonempty exact whole-word surface")
    try:
        value.encode("utf-8", "strict")
    except UnicodeEncodeError as exc:
        raise ValueError(f"{name} must contain valid Unicode scalars") from exc
    return value


def _tag(value: str, *, name: str) -> str:
    if (type(value) is not str or not value or value != value.strip()
            or any(ord(c) < 32 or ord(c) == 127 for c in value)):
        raise ValueError(f"{name} must be a printable nonempty identifier")
    try:
        value.encode("utf-8", "strict")
    except UnicodeEncodeError as exc:
        raise ValueError(f"{name} must contain valid Unicode scalars") from exc
    return value


@dataclass(frozen=True, slots=True)
class CueRule:
    """One caller-reviewed directional lexical clue tied to a focus surface.

    `suffix` is an explicitly requested surface suffix on ONE cue token.
    It does not certify morpheme boundaries, synonymy or part of speech.
    Distinct evidence families are *caller assertions*, not independence
    verified by this module.
    """

    focus: str
    sense_id: str
    cue: tuple[str, ...]
    side: str
    within_words: int
    family: str
    provider: str
    match: str = "exact"
    strength: float = 1.0
    provenance: str = "reviewed"


@dataclass(frozen=True, slots=True)
class CompiledCueRules:
    """Sealed, pickle-compatible original rules grouped by exact focus."""

    rules: tuple[CueRule, ...]
    by_focus: tuple[tuple[str, tuple[CueRule, ...]], ...]
    source_sha256: str

    def for_surface(self, surface: str) -> tuple[CueRule, ...]:
        _word(surface, name="surface")
        word = surface.casefold()
        keys = tuple(row[0] for row in self.by_focus)
        at = bisect_left(keys, word)
        return self.by_focus[at][1] if at < len(keys) and keys[at] == word else ()


@dataclass(frozen=True, slots=True)
class CueObservation:
    """Exact source coordinates for one verified directional cue match."""

    rule: CueRule
    cue_span: TextSpan
    byte_start: int
    byte_end: int
    word_distance: int

    @property
    def signal(self) -> EvidenceSignal:
        """Original WSD001 signal, no source text copied to audit detail."""
        return EvidenceSignal(
            sense_id=self.rule.sense_id,
            provider=self.rule.provider,
            family=self.rule.family,
            strength=self.rule.strength,
            detail=f"reviewed:{self.rule.provenance}@{self.cue_span.start}:{self.cue_span.end}",
        )


@dataclass(frozen=True, slots=True)
class RoutedCueDecision:
    """Original WSD001 routed result and exactly matched source evidence."""

    document_sha256: str
    rules_sha256: str
    mention: TextSpan
    observations: tuple[CueObservation, ...]
    routed: RoutedDecision

    @property
    def chosen_sense(self) -> str | None:
        return self.routed.chosen_sense

    @property
    def abstained(self) -> bool:
        return self.chosen_sense is None


def compile_cue_rules(rules: Iterable[CueRule]) -> CompiledCueRules:
    """Build caller-owned immutable lookup and source declaration fingerprint.

    Matching never reads or fetches a source corpus or lexical database.
    Duplicate declarations fail instead of artificially increasing support.
    """
    if isinstance(rules, (str, bytes)) or not isinstance(rules, Iterable):
        raise TypeError("expected an iterable of CueRule")
    rows = tuple(rules)
    if not rows or len(rows) > 10000:
        raise ValueError("reviewed cue inventory must contain 1..10000 rules")
    unique = set()
    for rule in rows:
        if type(rule) is not CueRule:
            raise TypeError("expected CueRule objects")
        _word(rule.focus, name="focus")
        _tag(rule.sense_id, name="sense_id")
        if type(rule.cue) is not tuple or not 1 <= len(rule.cue) <= 4:
            raise ValueError("cue must have 1..4 contiguous source words")
        for token in rule.cue:
            _word(token, name="cue token")
        if rule.side not in _DIRECTIONS or rule.match not in _MODES:
            raise ValueError("unknown cue direction/matching mode")
        if (type(rule.within_words) is not int
                or not len(rule.cue) <= rule.within_words <= 16):
            raise ValueError("cue distance must be a bounded whole-word window")
        if rule.match == "suffix" and (
                len(rule.cue) != 1 or len(rule.cue[0]) < 4):
            raise ValueError("suffix evidence must use one substantial reviewed cue")
        if (type(rule.strength) not in (int, float)
                or not math.isfinite(rule.strength)
                or not 0 < rule.strength <= 3):
            raise ValueError("cue strength must be positive finite <=3")
        for name in ("family", "provider", "provenance"):
            _tag(getattr(rule, name), name=name)
        # Normalize only the *lookup keys*, retaining exact original surfaces
        # and rule declarations for public inspection and reproducibility.
        signature = (
            rule.focus.casefold(), rule.sense_id,
            tuple(x.casefold() for x in rule.cue), rule.side,
            rule.within_words, rule.family, rule.provider,
            rule.match, rule.strength, rule.provenance,
        )
        if signature in unique:
            raise ValueError("duplicate normalized cue rule")
        unique.add(signature)

    sorted_rules = tuple(sorted(rows, key=lambda rule: (
        rule.focus.casefold(), rule.sense_id,
        rule.side, tuple(x.casefold() for x in rule.cue),
        rule.match, rule.within_words, rule.family, rule.provider,
        rule.strength, rule.provenance,
    )))
    lookup: dict[str, list[CueRule]] = {}
    for rule in sorted_rules:
        lookup.setdefault(rule.focus.casefold(), []).append(rule)
    raw = json.dumps(
        [asdict(x) for x in sorted_rules],
        ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode("utf-8", "strict")
    return CompiledCueRules(
        rules=sorted_rules,
        by_focus=tuple((key, tuple(value)) for key,value in sorted(lookup.items())),
        source_sha256=hashlib.sha256(raw).hexdigest(),
    )


def _window(
    document: ContextDocument, word_index: int, focus: str, side: str,
    maximum: int,
) -> tuple[TextSpan, ...]:
    """Visit at most sixteen adjacent source words; stop on focus/barriers."""
    words = document.words
    chosen: list[TextSpan] = []
    step = -1 if side == "before" else 1
    current = words[word_index]
    position = word_index + step
    while 0 <= position < len(words) and len(chosen) < maximum:
        token = words[position]
        gap = (document.text[token.end:current.start] if step < 0
               else document.text[current.end:token.start])
        if not _same_line_gap(gap):
            break
        if token.surface.casefold() == focus:
            break
        chosen.append(token)
        current = token
        position += step
    if step < 0:
        chosen.reverse()
    return tuple(chosen)


def _matches(tokens: tuple[TextSpan, ...], rule: CueRule) -> tuple[int, int, int] | None:
    """Return original word positions and farthest word-distance if matched."""
    n = len(rule.cue)
    folded = tuple(x.casefold() for x in rule.cue)
    positions = (
        range(len(tokens)-n, -1, -1) if rule.side == "before"
        else range(len(tokens)-n+1)
    )
    for start in positions:
        if start < 0:
            continue
        selected = tokens[start:start+n]
        farthest = (len(tokens)-start if rule.side == "before"
                    else start+n)
        if farthest > rule.within_words:
            continue
        actual = tuple(x.surface.casefold() for x in selected)
        if (actual == folded if rule.match == "exact"
                else actual[0].endswith(folded[0])):
            nearest = (len(tokens)-(start+n)+1 if rule.side == "before"
                       else start+1)
            return start, start+n, nearest
    return None


def collect_cue_evidence(
    document: ContextDocument, mention: TextSpan,
    rules: CompiledCueRules,
) -> tuple[CueObservation, ...]:
    """Collect original-codepoint and UTF-8-anchored cues for ONE occurrence.

    A non-horizontal-whitespace gap (including punctuation, slash, quotes,
    CR/LF, Unicode NEL/U+2028/U+2029) or another identical focus is a
    hard source boundary; cue evidence cannot leak across it.
    """
    if not isinstance(document, ContextDocument):
        raise TypeError("expected ContextDocument")
    if type(rules) is not CompiledCueRules:
        raise TypeError("expected CompiledCueRules")
    position = document.require_mention(mention)
    focus = mention.surface.casefold()
    relevant = rules.for_surface(mention.surface)
    if not relevant:
        return ()
    maximum = max(rule.within_words for rule in relevant)
    windows = {
        side: _window(document, position, focus, side, maximum)
        for side in _DIRECTIONS
    }
    out = []
    for rule in relevant:
        tokens = windows[rule.side]
        found = _matches(tokens, rule)
        if found is None:
            continue
        first, end, distance = found
        start_cp = tokens[first].start
        end_cp = tokens[end-1].end
        out.append(CueObservation(
            rule=rule,
            cue_span=TextSpan(start_cp, end_cp, document.text[start_cp:end_cp]),
            byte_start=document.byte_offsets[start_cp],
            byte_end=document.byte_offsets[end_cp],
            word_distance=distance,
        ))
    return tuple(out)


def route_cue_evidence(
    document: ContextDocument, mention: TextSpan,
    candidates: Iterable[SenseCandidate], rules: CompiledCueRules,
    *,
    extra_signals: Iterable[EvidenceSignal] = (),
    **policy,
) -> RoutedCueDecision:
    """Reuse WSD001's conservative family and abstention fusion unchanged."""
    candidate_items = tuple(candidates)
    if (any(not isinstance(c, SenseCandidate) for c in candidate_items)
            or not isinstance(rules, CompiledCueRules)):
        raise TypeError("expected original sense candidates and compiled rules")
    allowed = {c.sense_id for c in candidate_items}
    relevant = rules.for_surface(mention.surface) if isinstance(mention, TextSpan) else ()
    if any(rule.sense_id not in allowed for rule in relevant):
        raise ValueError("reviewed rule references undeclared sense candidate")
    observations = collect_cue_evidence(document, mention, rules)
    signals = tuple(x.signal for x in observations) + tuple(extra_signals)
    routed = route_evidence(document, mention, candidate_items, signals, **policy)
    return RoutedCueDecision(
        document_sha256=document.sha256, rules_sha256=rules.source_sha256,
        mention=mention, observations=observations, routed=routed,
    )
