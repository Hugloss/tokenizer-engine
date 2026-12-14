"""Source-bound, whole-phrase rewrites for independently selected meanings.

An idiom is not safely expanded by replacing only its head word. This opt-in
renderer consumes the entire reviewed phrase and checks optional neighboring
words in the *original* text. It never predicts meanings, discovers synonyms,
or modifies the reversible tokenizer input.
"""

from dataclasses import dataclass
import hashlib
import json
from types import MappingProxyType
import unicodedata
from typing import Iterable, Mapping

from .sense_fusion import TextSpan
from .sense_router import ContextDocument, RoutedDecision


def _word(value: str) -> None:
    if (type(value) is not str or not value or value != value.strip()
            or not all(c.isalnum() or c == "_" for c in value)):
        raise ValueError("phrase words must be exact, nonempty whole-word surfaces")
    try:
        value.encode("utf-8", errors="strict")
    except UnicodeEncodeError as exc:
        raise ValueError("phrase words require valid Unicode scalars") from exc


def _identifier(value: str) -> None:
    if type(value) is not str or not value or value != value.strip():
        raise ValueError("sense and source identifiers must be nonempty strings")
    try:
        value.encode("utf-8", errors="strict")
    except UnicodeEncodeError as exc:
        raise ValueError("invalid Unicode identifier") from exc
    if any(unicodedata.category(c) in ("Cc", "Zl", "Zp") for c in value):
        raise ValueError("sense and source identifiers may not contain controls")


def _phrase(value: str) -> None:
    if (type(value) is not str or not value or value != value.strip()
            or any(unicodedata.category(char) in ("Cc", "Zl", "Zp")
                   for char in value)):
        raise ValueError("replacement must be printable nonblank text")
    try:
        value.encode("utf-8", errors="strict")
    except UnicodeEncodeError as exc:
        raise ValueError("replacement requires valid Unicode scalars") from exc


@dataclass(frozen=True, slots=True)
class PhraseExpansionTemplate:
    """Reviewed full-span substitution, anchored to one selected sense.

    phrase_before/phrase_after are CONSUMED with the focus word; required_before
    and required_after are matching-only guards outside that consumed span.
    All four sequences use exact original word surfaces, never stemming or
    synonym inference. The source is a caller-declared review identifier.
    """

    sense_id: str
    focus_surface: str
    replacement: str
    phrase_before: tuple[str, ...] = ()
    phrase_after: tuple[str, ...] = ()
    required_before: tuple[str, ...] = ()
    required_after: tuple[str, ...] = ()
    source: str = "reviewed"


def _validate_template(template: PhraseExpansionTemplate) -> None:
    if not isinstance(template, PhraseExpansionTemplate):
        raise TypeError("expected PhraseExpansionTemplate")
    _identifier(template.sense_id)
    _word(template.focus_surface)
    _identifier(template.source)
    _phrase(template.replacement)
    for name in ("phrase_before", "phrase_after", "required_before", "required_after"):
        sequence = getattr(template, name)
        if type(sequence) is not tuple or len(sequence) > 16:
            raise ValueError(f"{name} must be a tuple of at most 16 words")
        for word in sequence:
            _word(word)


@dataclass(frozen=True, init=False, slots=True)
class CompiledPhraseTemplates:
    """Immutable indexed, auditable phrase declarations for repeated callers."""

    templates: tuple[PhraseExpansionTemplate, ...]
    by_key: Mapping[tuple[str, str], tuple[PhraseExpansionTemplate, ...]]
    source_sha256: str

    def __init__(self, templates: Iterable[PhraseExpansionTemplate]):
        entries = tuple(templates)
        index: dict[tuple[str, str], list[PhraseExpansionTemplate]] = {}
        for template in entries:
            _validate_template(template)
            index.setdefault((template.sense_id, template.focus_surface), []).append(template)
        manifest = [
            (t.sense_id, t.focus_surface, t.replacement, t.phrase_before,
             t.phrase_after, t.required_before, t.required_after, t.source)
            for t in entries
        ]
        raw = json.dumps(manifest, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        object.__setattr__(self, "templates", entries)
        object.__setattr__(self, "by_key", MappingProxyType({
            key: tuple(value) for key, value in index.items()
        }))
        object.__setattr__(self, "source_sha256", hashlib.sha256(raw).hexdigest())

    def for_mention(self, sense_id: str, surface: str) -> tuple[PhraseExpansionTemplate, ...]:
        """Get reviewed candidate phrases without a full template traversal."""
        return self.by_key.get((sense_id, surface), ())


@dataclass(frozen=True, slots=True)
class PhraseRewriteRecord:
    mention: TextSpan
    original_span: TextSpan
    chosen_sense: str | None
    reason: str
    replacement: str | None
    template_source: str | None
    old_byte_start: int
    old_byte_end: int
    new_start: int
    new_end: int
    new_byte_start: int
    new_byte_end: int

    @property
    def applied(self) -> bool:
        return self.reason == "expanded"


@dataclass(frozen=True, slots=True)
class RenderedPhrases:
    original: str
    derived: str
    records: tuple[PhraseRewriteRecord, ...]
    template_source_sha256: str


def _same_line_gap(text: str, left_end: int, right_start: int) -> bool:
    """Neighbor words must have a nonempty whitespace-only, same-line gap.

    Paragraphs and line breaks can invert discourse scope, so a reviewed
    local phrase must not silently match across a CR/LF boundary.
    """
    gap = text[left_end:right_start]
    # Only horizontal spacing is admitted. Unicode NEL/LINE/PARAGRAPH
    # separators (U+0085, U+2028, U+2029) are not treated as word joins.
    return bool(gap) and all(c == "\t" or unicodedata.category(c) == "Zs"
                             for c in gap)


def _match(document: ContextDocument, index: int,
           template: PhraseExpansionTemplate) -> TextSpan | None:
    """Validate every original word and punctuation-free gap around an anchor."""
    words = document.words
    text = document.text
    start, end = index, index + 1
    for expected in reversed(template.phrase_before):
        if (start == 0 or words[start - 1].surface != expected
                or not _same_line_gap(text, words[start - 1].end, words[start].start)):
            return None
        start -= 1
    for expected in template.phrase_after:
        if (end == len(words) or words[end].surface != expected
                or not _same_line_gap(text, words[end - 1].end, words[end].start)):
            return None
        end += 1
    outside_left = start
    for expected in reversed(template.required_before):
        if (outside_left == 0 or words[outside_left - 1].surface != expected
                or not _same_line_gap(text, words[outside_left - 1].end, words[outside_left].start)):
            return None
        outside_left -= 1
    outside_right = end
    for expected in template.required_after:
        if (outside_right == len(words) or words[outside_right].surface != expected
                or not _same_line_gap(text, words[outside_right - 1].end, words[outside_right].start)):
            return None
        outside_right += 1
    first, last = words[start].start, words[end - 1].end
    return TextSpan(first, last, text[first:last])


def render_phrases(
    document: ContextDocument,
    decisions: Iterable[RoutedDecision],
    templates: Iterable[PhraseExpansionTemplate] | CompiledPhraseTemplates,
) -> RenderedPhrases:
    """Derive a separate rewritten copy, never altering source text or senses.

    Match reviewed full phrases only after the caller has independently selected
    a sense. Source-hash mismatches, forged anchors and overlapping phrases are
    errors; missing guards, abstentions and conflicting templates keep the
    original text. Unreviewed semantic equivalence is never inferred.
    """
    if not isinstance(document, ContextDocument):
        raise TypeError("expected ContextDocument")
    compiled = (templates if isinstance(templates, CompiledPhraseTemplates)
                else CompiledPhraseTemplates(templates))
    pending = []
    for decision in tuple(decisions):
        if not isinstance(decision, RoutedDecision):
            raise TypeError("expected RoutedDecision")
        if decision.text_sha256 != document.sha256:
            raise ValueError("stale decision: document identity differs")
        mention = decision.decision.mention
        index = document.require_mention(mention)
        selected = decision.chosen_sense
        original = mention
        replacement = None
        template_source = None
        if decision.decision.abstained:
            reason = "abstained"
        else:
            matched = []
            for template in compiled.for_mention(selected, mention.surface):
                span = _match(document, index, template)
                if span is not None:
                    matched.append((span, template.replacement, template.source))
            alternatives = {(span.start, span.end, value) for span, value, _ in matched}
            if not matched:
                reason = "no_approved_template"
            elif len(alternatives) != 1:
                reason = "conflicting_templates"
            else:
                original, replacement, template_source = matched[0]
                reason = "expanded"
        pending.append((original, mention, selected, reason, replacement, template_source))

    # Order by original *consumed phrase* span, not by its interior focus.
    # This catches overlapping idioms even when their head words are distinct.
    pending.sort(key=lambda row: (row[0].start, row[0].end))
    output: list[str] = []
    records: list[PhraseRewriteRecord] = []
    old_cursor = new_cursor = new_byte_cursor = 0
    for original, mention, sense, reason, replacement, template_source in pending:
        if original.start < old_cursor:
            raise ValueError("overlapping or repeated phrase decisions")
        prefix = document.text[old_cursor:original.start]
        output.append(prefix)
        new_cursor += len(prefix)
        new_byte_cursor += len(prefix.encode("utf-8"))
        new_start, new_byte_start = new_cursor, new_byte_cursor
        rendered = replacement if replacement is not None else original.surface
        output.append(rendered)
        new_cursor += len(rendered)
        new_byte_cursor += len(rendered.encode("utf-8"))
        records.append(PhraseRewriteRecord(
            mention, original, sense, reason, replacement, template_source,
            document.byte_offsets[original.start], document.byte_offsets[original.end],
            new_start, new_cursor, new_byte_start, new_byte_cursor))
        old_cursor = original.end
    output.append(document.text[old_cursor:])
    return RenderedPhrases(
        document.text, "".join(output), tuple(records), compiled.source_sha256)
