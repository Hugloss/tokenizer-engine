"""Morphology relation schema (C6): inflection vs derivation vs lemma.

Schema and validation only -- no lemmatizer, no inflection analysis,
no Swedish accuracy claim. The schema exists so C7/C8 analyses and
admitted relation data (B4) share one shape, with the central guard
encoded in validation rather than convention:

**Stem sharing is not meaning equivalence.** A derivation
(``tillverka`` -> ``tillverkning``) or compound constituent relation
may never assert meaning equivalence; only inflection of the same
lexeme may. There is deliberately no ``stem_sharing`` relation kind:
shared stems are evidence for a relation, never the relation itself.

Direction is explicit: relations point from the analysed form to its
lemma/base, never implicitly both ways. Ambiguity is represented as
multiple relations for one surface, not resolved by the schema.
"""
from __future__ import annotations

from dataclasses import dataclass

from .contract import RelationAssertion, _check_name

RELATION_KINDS = frozenset((
    "inflection", "derivation", "lemma_of", "compound_constituent",
))

# Feature vocabulary is open (caller/data defined) but keys are
# validated as bounded names; values are scalars.
FEATURE_KEYS = frozenset((
    "pos", "number", "definiteness", "gender", "case", "tense",
    "mood", "voice", "degree", "derivational_suffix", "linker",
))


@dataclass(frozen=True)
class FormRef:
    surface: str
    lemma: str
    pos: str | None = None

    def __post_init__(self) -> None:
        for name in ("surface", "lemma", "pos"):
            if name == "pos" and self.pos is None:
                continue
            _check_name(getattr(self, name), name)


@dataclass(frozen=True)
class MorphRelation:
    """One directed relation from an analysed form to its base.

    ``source`` is the form as encountered; ``target`` is the lemma or
    derivational base. ``meaning_equivalence`` may be true only for
    inflection within one lexeme.
    """

    source: FormRef
    target: FormRef
    kind: str
    features: tuple[tuple[str, str], ...] = ()
    meaning_equivalence: bool = False

    def __post_init__(self) -> None:
        if type(self.meaning_equivalence) is not bool:
            raise ValueError("meaning_equivalence must be a boolean")
        if type(self.kind) is not str or self.kind not in RELATION_KINDS:
            raise ValueError(
                f"unknown morphology relation {self.kind!r}; stem sharing "
                "is evidence, not a relation kind")
        # Freeze both levels before checking or hashing the feature evidence.
        object.__setattr__(self, "features", tuple((k, v) for k, v in self.features))
        keys = [key for key, _ in self.features]
        if keys != sorted(set(keys)):
            raise ValueError("feature keys must be unique and sorted")
        unknown = set(keys) - FEATURE_KEYS
        if unknown:
            raise ValueError(f"unknown feature keys {sorted(unknown)}")
        for key, value in self.features:
            _check_name(value, f"feature {key}")
        if self.kind in ("inflection", "lemma_of"):
            positions = {self.source.pos, self.target.pos, dict(self.features).get("pos")}
            if len(positions - {None}) > 1:
                raise ValueError("one lexeme cannot have conflicting parts of speech")
        if self.kind == "inflection":
            if self.source.lemma != self.target.lemma:
                raise ValueError("inflection stays within one lexeme")
            if not set(keys) - {"derivational_suffix", "linker"}:
                raise ValueError("inflection requires grammatical features")
        if self.kind == "derivation":
            if self.source.lemma == self.target.lemma:
                raise ValueError("derivation creates a new lexeme")
        if self.kind == "lemma_of":
            if self.target.surface != self.target.lemma:
                raise ValueError("lemma_of target must be the citation form")
            if self.source.lemma != self.target.lemma:
                raise ValueError("lemma_of stays within one lexeme")
        if self.meaning_equivalence and self.kind != "inflection":
            raise ValueError(
                "only inflection may assert meaning equivalence; "
                "derivation and compounding change meaning")

    def to_relation_assertion(self) -> RelationAssertion:
        """Map onto the representation contract.

        ``derivation`` maps to the registered ``derivational`` kind.
        ``inflection``/``lemma_of`` are not yet in the contract
        registry; they pass through as unknown kinds, preserved and
        flagged per contract D4, pending a minor-version registry
        addition (decision recorded in docs/MORPHOLOGY_RELATIONS.md).
        """
        kind = {"derivation": "derivational"}.get(self.kind, self.kind)
        return RelationAssertion(
            kind=kind,
            source_label=self.source.surface,
            target_label=self.target.surface,
        )


@dataclass(frozen=True)
class MorphAnalysis:
    """All candidate relations for one surface; ambiguity is data."""

    surface: str
    relations: tuple[MorphRelation, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "relations", tuple(self.relations))
        for relation in self.relations:
            if not isinstance(relation, MorphRelation):
                raise TypeError("expected morphology relations")
            if relation.source.surface != self.surface:
                raise ValueError("relation source must match analysis surface")

    @property
    def ambiguous(self) -> bool:
        return len(set(self.relations)) > 1

    @property
    def unknown(self) -> bool:
        return not self.relations
