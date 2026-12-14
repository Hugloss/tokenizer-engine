"""Immutable, provenance-bearing *candidate* sense graph and reviewed surface forms.

Not a lexical database, a model, or a semantic truth oracle. Callers provide
all sense IDs, links and reviewed inflections from independently cleared data.
No network downloads, stemming, word replacement or implicit normalization.
"""

from dataclasses import asdict, dataclass
import hashlib
import json
from types import MappingProxyType
from typing import Iterable, Mapping

from .sense_router import ExpansionTemplate


RELATIONS = frozenset(("synonym", "related", "broader", "narrower", "derivational"))


def _text(value: str, *, name: str) -> str:
    if type(value) is not str or not value or value != value.strip():
        raise ValueError(f"{name} must be a nonempty plain string without outer whitespace")
    try:
        value.encode("utf-8", errors="strict")
    except UnicodeEncodeError as exc:
        raise ValueError(f"{name} is not valid Unicode") from exc
    if any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError(f"{name} contains a control character")
    return value


def _word_surface(value: str, *, name: str) -> str:
    _text(value, name=name)
    if not all(c.isalnum() or c == "_" for c in value):
        raise ValueError(f"{name} must be a single exact whole-word surface")
    return value


@dataclass(frozen=True)
class SenseRecord:
    sense_id: str
    lemma: str
    pos: str
    gloss: str
    provenance: str


@dataclass(frozen=True)
class SurfaceForm:
    surface: str
    sense_id: str


@dataclass(frozen=True)
class SenseRelation:
    source_id: str
    target_id: str
    kind: str
    provenance: str


@dataclass(frozen=True)
class ReviewedExpansion:
    source_id: str
    target_id: str
    surface: str
    replacement: str
    required_after: tuple[str, ...] = ()
    provenance: str = "reviewed"


@dataclass(frozen=True)
class LexiconInventory:
    senses: int
    surface_forms: int
    distinct_surfaces: int
    relations: int
    synonym_edges: int
    reviewed_expansions: int


class SenseLexicon:
    """Immutable indexed, direct-only lexical sense graph.

    A shared instance exposes surface_index / sense_index / relation_index and
    source_sha256, so consumers reuse all derived candidate lookups. The
    provenance fields are caller-declared and do not certify legal rights.
    """

    __slots__ = (
        "senses", "forms", "edges", "expansions", "sense_index", "surface_index",
        "relation_index", "_expansion_index", "source_sha256", "inventory", "_sealed",
    )

    def __setattr__(self, name: str, value: object) -> None:
        if getattr(self, "_sealed", False):
            raise AttributeError("SenseLexicon is immutable after construction")
        object.__setattr__(self, name, value)

    def __init__(self,
                 senses: Iterable[SenseRecord],
                 forms: Iterable[SurfaceForm],
                 relations: Iterable[SenseRelation],
                 expansions: Iterable[ReviewedExpansion] = ()):
        entries = tuple(senses)
        surface_forms = tuple(forms)
        edges = tuple(relations)
        reviewed = tuple(expansions)
        by_id: dict[str, SenseRecord] = {}
        for record in entries:
            if not isinstance(record, SenseRecord):
                raise TypeError("expected SenseRecord")
            for name in ("sense_id", "lemma", "pos", "gloss", "provenance"):
                _text(getattr(record, name), name=name)
            if record.sense_id in by_id:
                raise ValueError("duplicate sense identity")
            by_id[record.sense_id] = record

        surfaces: dict[str, list[SenseRecord]] = {}
        seen_forms: set[tuple[str, str]] = set()
        for form in surface_forms:
            if not isinstance(form, SurfaceForm):
                raise TypeError("expected SurfaceForm")
            _text(form.surface, name="surface")
            _text(form.sense_id, name="sense_id")
            if form.sense_id not in by_id:
                raise ValueError("surface form references unknown sense")
            key = (form.surface, form.sense_id)
            if key in seen_forms:
                raise ValueError("duplicate surface/sense form")
            seen_forms.add(key)
            surfaces.setdefault(form.surface, []).append(by_id[form.sense_id])

        by_relation: dict[str, list[SenseRelation]] = {sense: [] for sense in by_id}
        seen_links: set[tuple[str, str, str]] = set()
        for link in edges:
            if not isinstance(link, SenseRelation):
                raise TypeError("expected SenseRelation")
            for name in ("source_id", "target_id", "kind", "provenance"):
                _text(getattr(link, name), name=name)
            if link.kind not in RELATIONS:
                raise ValueError("unknown lexical relation kind")
            if link.source_id not in by_id or link.target_id not in by_id:
                raise ValueError("relation contains unknown sense identity")
            if link.source_id == link.target_id:
                raise ValueError("self-referential lexical edge")
            if (link.kind == "synonym" and
                    by_id[link.source_id].pos != by_id[link.target_id].pos):
                raise ValueError("reviewed synonyms must share POS in this API")
            key = (link.source_id, link.target_id, link.kind)
            if key in seen_links:
                raise ValueError("duplicate lexical relation")
            seen_links.add(key)
            by_relation[link.source_id].append(link)

        by_expansion: dict[tuple[str, str], list[ReviewedExpansion]] = {}
        seen_expansions: set[tuple] = set()
        for exp in reviewed:
            if not isinstance(exp, ReviewedExpansion):
                raise TypeError("expected ReviewedExpansion")
            for name in ("source_id", "target_id", "provenance"):
                _text(getattr(exp, name), name=name)
            _word_surface(exp.surface, name="source surface")
            _text(exp.replacement, name="replacement")
            if not isinstance(exp.required_after, tuple) or len(exp.required_after) > 16:
                raise ValueError("required_after must be a short tuple")
            for word in exp.required_after:
                _word_surface(word, name="required following word")
            if (exp.source_id, exp.target_id, "synonym") not in seen_links:
                raise ValueError("expansion requires an explicit direct synonym link")
            if (exp.surface, exp.source_id) not in seen_forms:
                raise ValueError("source surface not attested for its sense")
            if (exp.replacement, exp.target_id) not in seen_forms:
                raise ValueError("replacement surface not attested for target sense")
            key = (exp.source_id, exp.target_id, exp.surface, exp.replacement,
                   exp.required_after, exp.provenance)
            if key in seen_expansions:
                raise ValueError("duplicate reviewed expansion")
            seen_expansions.add(key)
            by_expansion.setdefault((exp.source_id, exp.surface), []).append(exp)

        self.senses = tuple(sorted(entries, key=lambda x: x.sense_id))
        self.forms = tuple(sorted(surface_forms, key=lambda x: (x.surface, x.sense_id)))
        self.edges = tuple(sorted(edges, key=lambda x: (
            x.source_id, x.target_id, x.kind, x.provenance)))
        self.expansions = tuple(sorted(reviewed, key=lambda x: (
            x.source_id, x.surface, x.target_id, x.required_after, x.replacement,
            x.provenance)))
        self.sense_index: Mapping[str, SenseRecord] = MappingProxyType(
            dict(sorted(by_id.items())))
        self.surface_index: Mapping[str, tuple[SenseRecord, ...]] = MappingProxyType(
            {s: tuple(sorted(v, key=lambda x: x.sense_id))
             for s, v in sorted(surfaces.items())})
        self.relation_index: Mapping[str, tuple[SenseRelation, ...]] = MappingProxyType(
            {s: tuple(sorted(v, key=lambda x: (x.kind, x.target_id, x.provenance)))
             for s, v in sorted(by_relation.items())})
        self._expansion_index: Mapping[tuple[str, str], tuple[ReviewedExpansion, ...]] = (
            MappingProxyType({key: tuple(sorted(value, key=lambda x: (
                x.required_after, x.target_id, x.replacement, x.provenance)))
                for key, value in sorted(by_expansion.items())}))
        manifest = {
            "senses": [asdict(x) for x in self.senses],
            "forms": [asdict(x) for x in self.forms],
            "edges": [asdict(x) for x in self.edges],
            "expansions": [asdict(x) for x in self.expansions],
        }
        original = json.dumps(manifest, sort_keys=True, ensure_ascii=False,
                              separators=(",", ":"), allow_nan=False).encode("utf-8")
        self.source_sha256 = hashlib.sha256(original).hexdigest()
        self.inventory = LexiconInventory(
            len(self.senses), len(self.forms), len(self.surface_index),
            len(self.edges), sum(x.kind == "synonym" for x in self.edges),
            len(self.expansions))
        self._sealed = True

    def lookup(self, surface: str, *, pos: str | None = None) -> tuple[SenseRecord, ...]:
        """Exact Unicode surface lookup; never assume one meaning is correct."""
        _text(surface, name="surface")
        if pos is not None:
            _text(pos, name="pos")
        return tuple(record for record in self.surface_index.get(surface, ())
                     if pos is None or record.pos == pos)

    def relations(self, sense_id: str, *, kind: str | None = None) -> tuple[SenseRelation, ...]:
        """Direct, non-transitive edges. All relation kinds remain inspectable."""
        if sense_id not in self.sense_index:
            raise ValueError("unknown sense identity")
        if kind is not None and kind not in RELATIONS:
            raise ValueError("unknown relation kind")
        return tuple(x for x in self.relation_index[sense_id]
                     if kind is None or x.kind == kind)

    def synonyms(self, sense_id: str) -> tuple[SenseRecord, ...]:
        """Only direct explicitly declared synonyms, never related/broader."""
        return tuple(self.sense_index[x.target_id]
                     for x in self.relations(sense_id, kind="synonym"))

    def approved_templates(self, sense_id: str,
                           surface: str) -> tuple[ExpansionTemplate, ...]:
        """Source-bound reviewed templates for WSD001, NOT automatic rewrites.

        A selected sense is required from an independent context model. The
        final renderer additionally checks the sentence and following words.
        """
        if sense_id not in self.sense_index:
            raise ValueError("unknown sense identity")
        _word_surface(surface, name="source surface")
        return tuple(ExpansionTemplate(exp.source_id, exp.surface, exp.replacement,
                                       exp.required_after, exp.provenance)
                     for exp in self._expansion_index.get((sense_id, surface), ()))
