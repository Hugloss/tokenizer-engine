"""Context-bound evidence routing and explicitly approved, optional paraphrases.

This is not a Swedish sense classifier or synonym database. Callers supply
sense candidates, evidence families, and reviewed surface-form templates.
EXP012's score fusion is reused without altering its frozen experiment code.
"""

from dataclasses import dataclass, field
import hashlib
import json
import math
from types import MappingProxyType
from typing import Iterable, Mapping

from .sense_fusion import (
    SenseCandidate, SenseDecision, SenseEvidence, TextSpan,
    resolve_sense, word_spans,
)


def _utf8(value: str) -> bytes:
    if type(value) is not str:
        raise TypeError("expected a plain string")
    try:
        return value.encode("utf-8", errors="strict")
    except UnicodeEncodeError as exc:
        raise ValueError("invalid Unicode scalar") from exc


def _identifier(value: str) -> str:
    _utf8(value)
    if not value or value != value.strip():
        raise ValueError("expected a nonempty identifier without surrounding whitespace")
    return value


@dataclass(frozen=True)
class ContextDocument:
    """One original text, precomputed word spans and codepoint/byte offsets.

    This is not a grapheme-cluster or dependency parser. Once created, it can
    be shared among per-mention providers without repeating word extraction.
    """
    text: str
    sha256: str
    words: tuple[TextSpan, ...]
    byte_offsets: tuple[int, ...] = field(repr=False)
    _word_index: Mapping[int, int] = field(repr=False, compare=False)
    surface_index: Mapping[str, tuple[TextSpan, ...]] | None = field(
        default=None, repr=False, compare=False)

    @classmethod
    def from_text(cls, text: str) -> "ContextDocument":
        raw = _utf8(text)
        offsets = [0]
        byte_pos = 0
        # The strict _utf8() call above has already rejected invalid scalars.
        # UTF-8 width depends only on the Unicode codepoint range.
        for char in text:
            codepoint = ord(char)
            byte_pos += (1 if codepoint < 0x80 else
                         2 if codepoint < 0x800 else
                         3 if codepoint < 0x10000 else 4)
            offsets.append(byte_pos)
        words = word_spans(text)
        by_surface: dict[str, list[TextSpan]] = {}
        for span in words:
            by_surface.setdefault(span.surface.casefold(), []).append(span)
        return cls(text, hashlib.sha256(raw).hexdigest(), words, tuple(offsets),
                   MappingProxyType({span.start: i for i, span in enumerate(words)}),
                   MappingProxyType({key: tuple(value)
                                     for key, value in by_surface.items()}))

    @property
    def word_start_index(self) -> Mapping[int, int]:
        """Read-only precomputed start-codepoint -> word ordinal index."""
        return self._word_index

    def mentions(self, surface: str) -> tuple[TextSpan, ...]:
        """Return whole word occurrences using the already extracted words."""
        _identifier(surface)
        if not all(c.isalnum() or c == "_" for c in surface):
            raise ValueError("surface must be a single whole-word form")
        # Reuse the once-built surface index for the normal from_text path.
        # Directly constructed legacy instances retain the original scan path.
        if self.surface_index is not None:
            return self.surface_index.get(surface.casefold(), ())
        return tuple(w for w in self.words if w.surface.casefold() == surface.casefold())

    def require_mention(self, mention: TextSpan) -> int:
        if not isinstance(mention, TextSpan) or type(mention.start) is not int:
            raise ValueError("invalid text mention")
        i = self._word_index.get(mention.start)
        if i is None or self.words[i] != mention:
            raise ValueError("mention does not match document word spans")
        return i

    def following_words(self, mention: TextSpan, n: int) -> tuple[str, ...]:
        """Consecutive words, halting at punctuation between their spans."""
        if type(n) is not int or n < 0 or n > 16:
            raise ValueError("invalid word count")
        idx = self.require_mention(mention)
        if n == 0:
            return ()
        previous = mention.end
        found = []
        # Do not copy the entire remaining sentence when only n <= 16 words
        # can possibly be needed. This matters for repeated early mentions.
        for position in range(idx + 1, len(self.words)):
            word = self.words[position]
            if any(not c.isspace() for c in self.text[previous:word.start]):
                break
            found.append(word.surface)
            if len(found) == n:
                break
            previous = word.end
        return tuple(found)


@dataclass(frozen=True)
class EvidenceSignal:
    sense_id: str
    provider: str
    family: str
    strength: float
    detail: str = ""


@dataclass(frozen=True)
class RoutedDecision:
    text_sha256: str
    decision: SenseDecision
    raw_signals: tuple[EvidenceSignal, ...]
    collapsed_evidence: tuple[SenseEvidence, ...]

    @property
    def chosen_sense(self) -> str | None:
        return self.decision.chosen_sense


@dataclass(frozen=True)
class ExpansionTemplate:
    """A reviewed surface-form rewrite, *not* an inferred synonym/lemma."""
    sense_id: str
    surface: str
    replacement: str
    required_after: tuple[str, ...] = ()
    source: str = "reviewed"


@dataclass(frozen=True)
class RewriteRecord:
    mention: TextSpan
    chosen_sense: str | None
    reason: str
    replacement: str | None
    old_byte_start: int
    old_byte_end: int
    new_start: int
    new_end: int
    new_byte_start: int
    new_byte_end: int

    @property
    def applied(self) -> bool:
        return self.reason == "expanded"


@dataclass(frozen=True)
class RenderedExpansion:
    original: str
    derived: str
    records: tuple[RewriteRecord, ...]


def route_evidence(document: ContextDocument, mention: TextSpan,
                   candidates: Iterable[SenseCandidate],
                   signals: Iterable[EvidenceSignal], **policy) -> RoutedDecision:
    """Fuse evidence by declared correlated-family, retaining raw provenance.

    Two differently named providers from the same family contribute only the
    strongest per-sense vote and count as ONE source. Provider families remain
    declarations by the caller, not statistically verified independence.
    """
    if not isinstance(document, ContextDocument):
        raise TypeError("document must be a ContextDocument")
    document.require_mention(mention)
    raw_signals = tuple(signals)
    maxima: dict[tuple[str, str], EvidenceSignal] = {}
    for signal in raw_signals:
        if not isinstance(signal, EvidenceSignal):
            raise TypeError("signals must be EvidenceSignal objects")
        for item in (signal.sense_id, signal.provider, signal.family):
            _identifier(item)
        _utf8(signal.detail)
        if (type(signal.strength) not in (int, float) or
                not math.isfinite(signal.strength) or signal.strength < 0):
            raise ValueError("signal strengths must be nonnegative and finite")
        key = (signal.sense_id, signal.family)
        previous = maxima.get(key)
        if (previous is None or signal.strength > previous.strength or
                (signal.strength == previous.strength and
                 (signal.provider, signal.detail) < (previous.provider, previous.detail))):
            maxima[key] = signal
    collapsed = tuple(SenseEvidence(sense, family, source.strength,
                                    f"{source.provider}: {source.detail}")
                      for (sense, family), source in sorted(maxima.items()))
    result = resolve_sense(document.text, mention, tuple(candidates), collapsed, **policy)
    return RoutedDecision(document.sha256, result, raw_signals, collapsed)


def _checked_template(template: ExpansionTemplate) -> None:
    if not isinstance(template, ExpansionTemplate):
        raise TypeError("templates must be ExpansionTemplate objects")
    _identifier(template.sense_id)
    _identifier(template.surface)
    _identifier(template.source)
    _utf8(template.replacement)
    if (not template.replacement or template.replacement != template.replacement.strip() or
            any(ord(c) < 32 or ord(c) == 127 for c in template.replacement)):
        raise ValueError("replacement requires printable, nonblank text")
    if not isinstance(template.required_after, tuple) or len(template.required_after) > 16:
        raise ValueError("required_after must be a short tuple")
    for word in template.required_after:
        _identifier(word)
        if not all(c.isalnum() or c == "_" for c in word):
            raise ValueError("required_after elements must be single word surfaces")



@dataclass(frozen=True, init=False, slots=True)
class CompiledExpansionTemplates:
    """Reusable, immutable validated templates keyed by exact sense and form.

    Compile once for repeated documents/mentions. A regular tuple passed to
    render_approved retains its legacy one-shot validation and scan behavior.
    The read-only by_key map and ordered templates are public derived evidence.
    """

    templates: tuple[ExpansionTemplate, ...]
    by_key: Mapping[tuple[str, str], tuple[ExpansionTemplate, ...]]
    source_sha256: str

    def __init__(self, templates: Iterable[ExpansionTemplate]):
        entries = tuple(templates)
        index: dict[tuple[str, str], list[ExpansionTemplate]] = {}
        for template in entries:
            _checked_template(template)
            index.setdefault((template.sense_id, template.surface), []).append(template)
        manifest = [
            (t.sense_id, t.surface, t.replacement, t.required_after, t.source)
            for t in entries
        ]
        raw = json.dumps(manifest, ensure_ascii=False, separators=(",", ":"),
                         allow_nan=False).encode("utf-8")
        object.__setattr__(self, "templates", entries)
        object.__setattr__(self, "by_key", MappingProxyType(
            {key: tuple(values) for key, values in index.items()}))
        object.__setattr__(self, "source_sha256", hashlib.sha256(raw).hexdigest())

    def for_mention(self, sense_id: str,
                    surface: str) -> tuple[ExpansionTemplate, ...]:
        """Return ordered exact-sense templates without rescanning the source."""
        _identifier(sense_id)
        _identifier(surface)
        return self.by_key.get((sense_id, surface), ())


def render_approved(document: ContextDocument,
                    decisions: Iterable[RoutedDecision],
                    templates: Iterable[ExpansionTemplate] | CompiledExpansionTemplates) -> RenderedExpansion:
    """Build a separate rewrite only where sense and reviewed template agree.

    No automatic lemmatization, synonym substitution or probabilistic rewrite.
    A stale context hash or repeated/overlapping mention is a hard error.
    For ambiguous/unknown surface templates, preserve the original mention.
    """
    if not isinstance(document, ContextDocument):
        raise TypeError("document must be a ContextDocument")
    choices = tuple(decisions)
    if isinstance(templates, CompiledExpansionTemplates):
        approved = templates
    else:
        approved = tuple(templates)
        for template in approved:
            _checked_template(template)
    if not all(isinstance(d, RoutedDecision) for d in choices):
        raise TypeError("decisions must be RoutedDecision objects")
    for item in choices:
        if item.text_sha256 != document.sha256:
            raise ValueError("stale decision: original document changed")
        document.require_mention(item.decision.mention)
    ordered = sorted(choices, key=lambda x: x.decision.mention.start)
    cursor = 0
    byte_cursor = 0
    last = 0
    output = []
    records = []
    for item in ordered:
        mention = item.decision.mention
        if mention.start < last:
            raise ValueError("overlapping or repeated decisions")
        prefix = document.text[last:mention.start]
        output.append(prefix)
        cursor += len(prefix)
        byte_cursor += len(prefix.encode("utf-8"))
        begin = cursor
        begin_bytes = byte_cursor
        replacement = None
        if item.decision.abstained:
            reason = "abstained"
        else:
            relevant = (approved.for_mention(item.chosen_sense, mention.surface)
                        if isinstance(approved, CompiledExpansionTemplates)
                        else tuple(t for t in approved if t.sense_id == item.chosen_sense
                                   and t.surface == mention.surface))
            # Read the source sentence once for this mention. Every candidate
            # template compares against these same original word offsets.
            max_after = max((len(t.required_after) for t in relevant), default=0)
            following = document.following_words(mention, max_after)
            applicable = [t for t in relevant
                          if following[:len(t.required_after)] == t.required_after]
            alternatives = {t.replacement for t in applicable}
            if not applicable:
                reason = "no_approved_template"
            elif len(alternatives) != 1:
                reason = "conflicting_templates"
            else:
                replacement = next(iter(alternatives))
                reason = "expanded"
        new_surface = replacement if replacement is not None else mention.surface
        output.append(new_surface)
        cursor += len(new_surface)
        byte_cursor += len(new_surface.encode("utf-8"))
        records.append(RewriteRecord(
            mention, item.chosen_sense, reason, replacement,
            document.byte_offsets[mention.start], document.byte_offsets[mention.end],
            begin, cursor, begin_bytes, byte_cursor))
        last = mention.end
    output.append(document.text[last:])
    return RenderedExpansion(document.text, "".join(output), tuple(records))
