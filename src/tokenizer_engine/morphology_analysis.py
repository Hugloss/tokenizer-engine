"""Caller-lexicon morphology analysis (C7 inflection / C8 derivation).

Analysis over the C6 schema in :mod:`tokenizer_engine.morphology`.
The caller supplies the lexicon (citation form -> part of speech);
no Swedish dictionary, frequency table or trained model is shipped
with the package, and no accuracy claim is made: the suffix
inventories below are bounded mechanism controls, in the same spirit
as ``compounds._HEAD_INFLECTION_SUFFIXES``. They overgenerate for
some lexemes (no declension class, no stem-vowel changes such as
``bok``/``böcker`` or ``man``/``män``) and undergenerate for others,
so gold evaluation must decide whether any recall gain outweighs
the false analyses. Authored fixtures only.

Guards, enforced by construction and by the C6 schema:

- **Exact-lemma short-circuit (false-merge guard).** If the surface
  is itself a lexicon lemma, keep its identity and any explicitly
  attested paradigm readings. Do not generate rule-based alternatives. A known distinct lexeme is never merged into another
  lexeme by stem sharing, however regular the suffix stripping
  looks.
- **Inflection stays within one lexeme.** A suffix is stripped only
  when the remaining stem is *exactly* a lexicon lemma of a
  compatible part of speech, and the relation records grammatical
  features (number/definiteness/tense/degree). Ambiguity (e.g. a
  noun plural and a verb present form from the same stem) is
  returned as multiple relations, never resolved here.
- **Derivation never asserts meaning equivalence.** The C6 schema
  rejects ``meaning_equivalence`` for derivations; this module
  never sets it. A derivation creates a new lexeme whose lemma is
  the surface itself, related to a derivational base.
- **Abstention.** A form with no exact lemma, inflection or
  derivation candidate is an empty :class:`MorphAnalysis`
  (``unknown``), distinct from a confident simplex.
- **Explicit paradigms outrank rules.** ``paradigms`` maps a
  lexicon lemma to caller-attested forms with grammatical
  features. An attested form (e.g. ``böcker`` -> ``bok``,
  ``sprang`` -> ``springa``) yields exactly its attested
  inflection relation(s); suffix rules never run for it, so
  irregulars are resolved by evidence, not by guessing.

Contract emission: :meth:`MorphologyAnalyzer.annotations` maps each
relation to a contract :class:`Annotation` (kind ``"lemma"``, label
the target lemma) spanning the whole form, and each relation also
exposes its :meth:`MorphRelation.to_relation_assertion` mapping.
"""
from __future__ import annotations

from dataclasses import dataclass

from .contract import Annotation, Provenance, SourceText, Span, _check_name
from .morphology import FormRef, MorphAnalysis, MorphRelation
from .productive_morphology import inflection_candidates, derivation_candidates

# Bounded parts of speech the suffix inventories distinguish.
POS = frozenset(("noun", "verb", "adjective", "adverb"))

# Noun inflection: (suffix, features). Longest suffixes are tried
# first by sorting on length at use, so "arna" wins over "na".
# The definite singular/plural suffixes (-en/-et/-n/-t) do not
# determine number from the suffix alone (boken vs husen both take
# -en), so only definiteness is recorded; number is left
# undetermined rather than guessed.
_NOUN_INFLECTIONS: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = (
    ("en", (("definiteness", "definite"),)),
    ("et", (("definiteness", "definite"),)),
    ("n", (("definiteness", "definite"),)),
    ("t", (("definiteness", "definite"),)),
    ("ar", (("number", "plural"),)),
    ("er", (("number", "plural"),)),
    ("or", (("number", "plural"),)),
    ("arna", (("definiteness", "definite"), ("number", "plural"))),
    ("erna", (("definiteness", "definite"), ("number", "plural"))),
    ("orna", (("definiteness", "definite"), ("number", "plural"))),
    ("na", (("definiteness", "definite"), ("number", "plural"))),
)
# Final -a/-e stems drop that vowel before some plural suffixes:
# flicka/flickor/flickorna, pojke/pojkar/pojkarna. The dropped vowel
# is recorded as the lemma's final character in the stem check.
_DROP_A = ("or", "orna")
_DROP_E = ("ar", "arna")

# Verb inflection: (suffix, features). Present -ar and past -de/-te
# only; irregular preterites (sprang, såg) are not generated.
_VERB_INFLECTIONS: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = (
    ("ar", (("tense", "present"),)),
    ("de", (("tense", "past"),)),
    ("te", (("tense", "past"),)),
)

# Adjective comparative/superlative: (suffix, features). Stem must
# be exact; vowel-changing forms (stor/större/störst) abstain.
_ADJECTIVE_INFLECTIONS: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = (
    ("are", (("degree", "comparative"),)),
    ("ere", (("degree", "comparative"),)),
    ("re", (("degree", "comparative"),)),
    ("ast", (("degree", "superlative"),)),
    ("est", (("degree", "superlative"),)),
)

# Derivation: suffix -> (allowed base parts of speech, base
# reconstruction attempts). The derived stem may be the base itself
# (snabbhet <- snabb) or the base infinitive minus its final -a/-e
# (tillverkning <- tillverka, arbetande <- arbeta, läsbar <- läsa).
# Return every compatible attested base for each suffix. Base-POS restrictions keep e.g. adjective
# comparatives (snabbare) from being misread as agent nouns.
_DERIVATIONS: tuple[tuple[str, frozenset, tuple[str, ...]], ...] = (
    ("ning", frozenset(("verb",)), ("", "a", "e")),
    ("het", frozenset(("adjective", "noun")), ("",)),
    ("skap", frozenset(("noun",)), ("",)),
    ("ande", frozenset(("verb",)), ("", "a", "e")),
    ("ende", frozenset(("verb",)), ("", "a", "e")),
    ("bar", frozenset(("verb",)), ("", "a", "e")),
    ("are", frozenset(("verb",)), ("", "a", "e")),  # agent noun: läsare <- läsa
    # Adjective derivations from noun bases: hjälplös <- hjälp.
    # -ig attaches to the exact base (viktig <- vikt).
    ("lös", frozenset(("noun",)), ("",)),
    ("ig", frozenset(("noun",)), ("",)),
)


@dataclass(frozen=True)
class Lexeme:
    """One caller-supplied citation form."""

    lemma: str
    pos: str

    def __post_init__(self) -> None:
        _check_name(self.lemma, "lemma")
        if self.pos not in POS:
            raise ValueError(f"unknown part of speech {self.pos!r}")


class MorphologyAnalyzer:
    """Inflection (C7) and derivation (C8) analysis over a caller lexicon.

    ``lexicon`` maps citation form -> part of speech, or is an
    iterable of :class:`Lexeme`. Entries are frozen at construction;
    the analyzer holds no weights and no shipped vocabulary.
    """

    def __init__(self, lexicon, paradigms=None, *, rule_profile="bounded"):
        if type(rule_profile) is not str or rule_profile not in ("bounded", "productive"):
            raise ValueError("unknown morphology rule profile")
        self.rule_profile = rule_profile
        entries: dict[str, str] = {}
        if hasattr(lexicon, "items"):
            items = ((lemma, pos) for lemma, pos in lexicon.items())
        else:
            items = ((entry.lemma, entry.pos) for entry in lexicon)
        for lemma, pos in items:
            if type(lemma) is not str or type(pos) is not str:
                raise TypeError("lexicon entries must be string lemma and pos")
            lexeme = Lexeme(lemma, pos)
            if lexeme.lemma in entries:
                raise ValueError(f"duplicate lexeme {lexeme.lemma!r}")
            entries[lexeme.lemma] = lexeme.pos
        if not entries:
            raise ValueError("lexicon must not be empty")
        self._lexicon = entries
        # Explicit paradigms: form -> [(lemma, pos, features)].
        # Caller-attested forms (including irregulars the suffix
        # inventories cannot generate) outrank rule-based analysis.
        self._explicit: dict[str, list[tuple[str, str, tuple]]] = {}
        if paradigms:
            if not hasattr(paradigms, "items"):
                raise TypeError("paradigms must map lemma -> form -> features")
            for lemma, forms in paradigms.items():
                pos = entries.get(lemma)
                if pos is None:
                    raise ValueError(
                        f"paradigm lemma {lemma!r} is not in the lexicon")
                if not hasattr(forms, "items") or not forms:
                    raise ValueError(f"paradigm for {lemma!r} must be nonempty")
                for form, features in forms.items():
                    _check_name(form, "paradigm form")
                    if form == lemma:
                        raise ValueError(
                            "paradigm form must differ from its lemma")
                    frozen = tuple((k, v) for k, v in features)
                    # Fail fast: the C6 schema validates features and
                    # requires grammatical evidence for inflection.
                    MorphRelation(FormRef(form, lemma, pos),
                                  FormRef(lemma, lemma, pos),
                                  "inflection", features=frozen,
                                  meaning_equivalence=True)
                    self._explicit.setdefault(form, []).append(
                        (lemma, pos, frozen))

    @property
    def lexicon(self) -> dict[str, str]:
        return dict(self._lexicon)

    def analyze(self, form: str) -> MorphAnalysis:
        """All candidate relations for ``form``; empty means unknown."""
        _check_name(form, "form")
        relations = self._citation_and_attested(form)
        if not relations:
            relations.extend(self._inflections(form))
            relations.extend(self._derivations(form))
        return self._result(form, relations)

    def analyze_inflection(self, form: str) -> MorphAnalysis:
        """Explicit C7 query; preserve citation identity and attested paradigms.

        A derivational relation is not evidence that an inflected form
        belongs to a lexeme. This opt-in query does not change analyze().
        """
        _check_name(form, "form")
        relations = self._citation_and_attested(form)
        if not relations:
            relations.extend(self._inflections(form))
        return self._result(form, relations)

    def analyze_derivation(self, form: str) -> MorphAnalysis:
        """Explicit C8 query; citation identity does not disprove derivation.

        The derived lexeme remains its own lemma. No relation is asserted
        to be meaning-equivalent, and competing bases remain ambiguous.
        This returns bounded rule candidates, not verified lexical truth.
        """
        _check_name(form, "form")
        return self._result(form, self._derivations(form))

    def _citation_and_attested(self, form):
        relations: list[MorphRelation] = []
        if form in self._lexicon:
            identity = FormRef(form, form, self._lexicon[form])
            relations.append(MorphRelation(identity, identity, "lemma_of"))
        for lemma, pos, features in self._explicit.get(form, ()):
            relations.append(MorphRelation(
                FormRef(form, lemma, pos), FormRef(lemma, lemma, pos),
                "inflection", features=features, meaning_equivalence=True))
        return relations

    @staticmethod
    def _result(form, relations):
        # Deterministic order independent of dict/set iteration.
        relations.sort(key=lambda r: (r.kind, r.target.lemma,
                                      r.features, r.target.pos or ""))
        # De-duplicate identical relations (e.g. suffix and drop-vowel
        # routes converging on the same lemma with the same features).
        unique: list[MorphRelation] = []
        for relation in relations:
            if relation not in unique:
                unique.append(relation)
        return MorphAnalysis(form, tuple(unique))

    def _inflections(self, form: str) -> list[MorphRelation]:
        if self.rule_profile == "productive":
            return [MorphRelation(FormRef(form, lemma, pos), FormRef(lemma, lemma, pos),
                                  "inflection", features=features, meaning_equivalence=True)
                    for lemma, pos, features in inflection_candidates(form, self._lexicon)]
        relations: list[MorphRelation] = []
        for pos, inventory in (("noun", _NOUN_INFLECTIONS),
                               ("verb", _VERB_INFLECTIONS),
                               ("adjective", _ADJECTIVE_INFLECTIONS)):
            for suffix, features in sorted(inventory, key=lambda item: -len(item[0])):
                if not form.endswith(suffix):
                    continue
                stem = form[: -len(suffix)] if suffix else form
                if not stem:
                    continue
                candidates = [stem]
                # Drop-final-vowel noun plurals: stem is the lemma
                # minus its final -a/-e, which the suffix replaced.
                if pos == "noun":
                    if suffix in _DROP_A:
                        candidates.append(stem + "a")
                    if suffix in _DROP_E:
                        candidates.append(stem + "e")
                # Verb present replaces the infinitive -a/-e:
                # laga -> lagar (stem lag- + ar).
                if pos == "verb":
                    candidates.extend((stem + "a", stem + "e"))
                for lemma in candidates:
                    if self._lexicon.get(lemma) == pos:
                        relations.append(MorphRelation(
                            FormRef(form, lemma, pos),
                            FormRef(lemma, lemma, pos),
                            "inflection", features=features,
                            meaning_equivalence=True))
        return relations

    def _derivations(self, form: str) -> list[MorphRelation]:
        if self.rule_profile == "productive":
            return [MorphRelation(FormRef(form, form), FormRef(base, base, pos),
                                  "derivation", features=features)
                    for base, pos, features in derivation_candidates(
                        form, self._lexicon, _DERIVATIONS)]
        relations: list[MorphRelation] = []
        for suffix, allowed_pos, additions in sorted(
                _DERIVATIONS, key=lambda item: -len(item[0])):
            if not form.endswith(suffix):
                continue
            stem = form[: -len(suffix)]
            if not stem:
                continue
            candidates = [stem + addition for addition in additions]
            for base in candidates:
                pos = self._lexicon.get(base)
                if pos in allowed_pos:
                    relations.append(MorphRelation(
                        FormRef(form, form),
                        FormRef(base, base, pos),
                        "derivation",
                        features=(("derivational_suffix", suffix),)))
        return relations

    def annotations(self, form: str, *, language: str | None = None,
                    provenance: Provenance | None = None) -> tuple[Annotation, ...]:
        """Contract annotations for ``form``: one ``lemma`` span per relation.

        Unknown forms yield no annotations (abstention is represented
        by the empty :class:`MorphAnalysis`, not by a guessed lemma).
        Derivation relations additionally map through
        :meth:`MorphRelation.to_relation_assertion`.
        """
        analysis = self.analyze(form)
        if analysis.unknown:
            return ()
        source = SourceText(form, language=language)
        span = Span.of(source, 0, source.codepoint_length)
        prov = provenance or Provenance(
            origin="derived", producer="tokenizer_engine.morphology_analysis")
        return tuple(
            Annotation(kind="lemma", span=span, label=relation.target.lemma,
                       provenance=prov)
            for relation in analysis.relations)
