"""Task-neutral, source-auditable evidence fusion for contextual word senses.

No lexical data, model downloads, task labels, or learned probabilities are
embedded here. Scored evidence is caller-supplied. Its weights are heuristic
strengths, *not* probabilities. The original source surface is never changed;
optional paraphrase rendering creates a separate derived string.
"""

from dataclasses import dataclass
import math
import re
from typing import Iterable


@dataclass(frozen=True)
class TextSpan:
    start: int
    end: int
    surface: str


@dataclass(frozen=True)
class SenseCandidate:
    sense_id: str
    paraphrase: str


@dataclass(frozen=True)
class SenseEvidence:
    sense_id: str
    source: str
    strength: float
    detail: str = ""


@dataclass(frozen=True)
class SenseScore:
    sense_id: str
    score: float
    sources: tuple[str, ...]


@dataclass(frozen=True)
class SenseDecision:
    mention: TextSpan
    chosen_sense: str | None
    paraphrase: str | None
    reason: str
    scores: tuple[SenseScore, ...]
    evidence: tuple[SenseEvidence, ...]

    @property
    def abstained(self) -> bool:
        return self.chosen_sense is None


def _checked_text(text: str) -> None:
    if type(text) is not str:
        raise TypeError("text must be a plain string")
    try:
        text.encode("utf-8", errors="strict")
    except UnicodeEncodeError as exc:
        raise ValueError("text must be valid UTF-8 Unicode scalars") from exc


def word_spans(text: str) -> tuple[TextSpan, ...]:
    """Unicode-word spans in codepoint offsets; never normalize the source."""
    _checked_text(text)
    return tuple(TextSpan(m.start(), m.end(), m.group())
                 for m in re.finditer(r"\w+", text, flags=re.UNICODE))


def find_mentions(text: str, surface: str) -> tuple[TextSpan, ...]:
    """Find complete-word occurrences, including repeated identical forms."""
    _checked_text(text)
    _checked_text(surface)
    if not surface or not all(c.isalnum() or c == "_" for c in surface):
        raise ValueError("surface must be a nonempty whole-word form")
    pat = r"(?<!\w)" + re.escape(surface) + r"(?!\w)"
    return tuple(TextSpan(m.start(), m.end(), m.group())
                 for m in re.finditer(pat, text, flags=re.IGNORECASE | re.UNICODE))


def _is_whole_word(text: str, start: int, end: int) -> bool:
    return ((start == 0 or not (text[start - 1].isalnum() or text[start - 1] == "_"))
            and (end == len(text) or not (text[end].isalnum() or text[end] == "_")))


def resolve_sense(text: str, mention: TextSpan,
                  candidates: Iterable[SenseCandidate],
                  evidence: Iterable[SenseEvidence], *,
                  min_score: float = 2.0, min_margin: float = 1.0,
                  min_sources: int = 2, per_source_cap: float = 3.0) -> SenseDecision:
    """Select a meaning or explicitly abstain; retain all scored alternatives.

    Duplicate evidence from the same (sense_id, source) contributes at most
    its strongest weight, limited by per_source_cap. Named sources are not
    guaranteed independent: the caller must audit correlation and validity.
    Score/margin cutoffs are policy parameters, not calibrated probabilities.
    """
    _checked_text(text)
    if (not isinstance(mention, TextSpan) or
            type(mention.start) is not int or type(mention.end) is not int or
            not 0 <= mention.start < mention.end <= len(text) or
            text[mention.start:mention.end] != mention.surface or
            not mention.surface or any(c.isspace() for c in mention.surface) or
            not _is_whole_word(text, mention.start, mention.end)):
        raise ValueError("mention must exactly cover a nonempty original span")
    candidate_items = tuple(candidates)
    evidence_items = tuple(evidence)
    if (len(candidate_items) < 2 or
            any(not isinstance(c, SenseCandidate) or
                not isinstance(c.sense_id, str) or not c.sense_id or
                not isinstance(c.paraphrase, str) or not c.paraphrase
                for c in candidate_items)):
        raise ValueError("provide at least two valid sense candidates with paraphrases")
    for candidate in candidate_items:
        _checked_text(candidate.paraphrase)
    ids = {c.sense_id for c in candidate_items}
    if len(ids) != len(candidate_items):
        raise ValueError("sense IDs must be unique")
    if (type(min_sources) is not int or min_sources < 1 or
            any(type(v) not in (int, float) or not math.isfinite(v) or v < 0
                for v in (min_score, min_margin)) or
            type(per_source_cap) not in (int, float) or
            not math.isfinite(per_source_cap) or per_source_cap <= 0):
        raise ValueError("invalid decision policy")
    source_max: dict[tuple[str, str], float] = {}
    for item in evidence_items:
        if (not isinstance(item, SenseEvidence) or item.sense_id not in ids or
                not isinstance(item.source, str) or not item.source or
                type(item.strength) not in (int, float) or
                not math.isfinite(item.strength) or item.strength < 0 or
                not isinstance(item.detail, str)):
            raise ValueError("invalid evidence or unknown sense")
        key = (item.sense_id, item.source)
        source_max[key] = max(source_max.get(key, 0.0),
                              min(float(item.strength), per_source_cap))
    scores = []
    for sense_id in ids:
        sources = tuple(sorted(src for (sid, src), weight in source_max.items()
                               if sid == sense_id and weight > 0))
        score = sum(source_max[(sense_id, src)] for src in sources)
        scores.append(SenseScore(sense_id, score, sources))
    scores.sort(key=lambda result: (-result.score, result.sense_id))
    winner, runner_up = scores[:2]
    if not evidence_items or winner.score == 0:
        reason = "no_evidence"
    elif winner.score < min_score:
        reason = "low_support"
    elif len(winner.sources) < min_sources:
        reason = "too_few_sources"
    elif winner.score - runner_up.score < min_margin:
        reason = "conflicting_evidence"
    else:
        reason = "selected"
    chosen = winner.sense_id if reason == "selected" else None
    expansion = next(c.paraphrase for c in candidate_items
                     if c.sense_id == chosen) if chosen else None
    return SenseDecision(mention, chosen, expansion, reason,
                         tuple(scores), evidence_items)


def render_expansions(text: str, decisions: Iterable[SenseDecision]) -> str:
    """Derive a paraphrased string; preserve original text separately.

    Includes explicit collision checking and exact original-span validation.
    Callers should use the original \`text\` for reversible tokenization.
    """
    _checked_text(text)
    ordered = sorted(tuple(decisions), key=lambda d: d.mention.start)
    pos = 0
    parts = []
    for decision in ordered:
        if not isinstance(decision, SenseDecision):
            raise TypeError("expected SenseDecision")
        m = decision.mention
        if (m.start < pos or m.end > len(text) or
                text[m.start:m.end] != m.surface or
                not _is_whole_word(text, m.start, m.end)):
            raise ValueError("overlapping or stale original text spans")
        if not decision.abstained and not decision.paraphrase:
            raise ValueError("a selected sense requires a nonempty paraphrase")
        parts.extend((text[pos:m.start],
                      decision.paraphrase if not decision.abstained else m.surface))
        pos = m.end
    parts.append(text[pos:])
    return "".join(parts)
