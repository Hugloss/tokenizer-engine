"""Conservative, opt-in Swedish productive spelling rules.

These are reversible candidate transformations, not lexical truth or
declension classes. All bases must be exact citation entries of a compatible
POS. Return competing readings without guessing a winner. No corpus labels,
frequency weights, lexeme exceptions, or trained data enter this module.
"""
from collections.abc import Mapping

_NOM = (("definiteness", "indefinite"), ("number", "plural"))
_DEF_PL = (("definiteness", "definite"), ("number", "plural"))
_DEF_SG = (("definiteness", "definite"), ("number", "singular"))
_DEF = (("definiteness", "definite"),)
_INDEF = (("definiteness", "indefinite"),)
_PRESENT = (("tense", "present"),)
_PAST = (("tense", "past"),)
_POSITIVE = (("degree", "positive"),)
_COMPARATIVE = (("degree", "comparative"),)
_SUPERLATIVE = (("degree", "superlative"),)

# Only -et/-t determine singular among these productive definite endings.
# -en/-n overlap classes; leave number unspecified instead of assigning it.
# Drop-vowel reconstructions are limited to the documented suffix families.
_NOUN = (
    ("arna", _DEF_PL, ("", "e")),
    ("erna", _DEF_PL, ("",)),
    ("orna", _DEF_PL, ("", "a")),
    ("na", _DEF_PL, ("",)),
    ("ar", _NOM, ("", "e")),
    ("er", _NOM, ("",)),
    ("or", _NOM, ("", "a")),
    ("r", _NOM, ("",)),
    ("et", _DEF_SG, ("",)),
    ("t", _DEF_SG, ("",)),
    ("en", _DEF, ("",)),
    ("n", _DEF, ("",)),
)
_VERB = (
    ("ar", _PRESENT, ("a",)),
    ("er", _PRESENT, ("a", "e")),
    ("r", _PRESENT, ("",)),
    ("ade", _PAST, ("a",)),
    ("de", _PAST, ("", "a", "e")),
    ("te", _PAST, ("", "a", "e")),
    ("dde", _PAST, ("",)),
)
_ADJECTIVE = (
    ("are", _COMPARATIVE, ("",)), ("ere", _COMPARATIVE, ("",)),
    ("re", _COMPARATIVE, ("",)),
    ("aste", _SUPERLATIVE, ("",)), ("este", _SUPERLATIVE, ("",)),
    ("ast", _SUPERLATIVE, ("",)), ("est", _SUPERLATIVE, ("",)),
    ("t", _POSITIVE, ("",)), ("tt", _POSITIVE, ("",)),
    ("a", _POSITIVE, ("",)), ("e", _POSITIVE, ("",)),
)
_VOWELS = frozenset("aeiouyåäöAEIOUYÅÄÖ")


def _match(form, lexicon, pos, inventory):
    for suffix, features, additions in inventory:
        if not form.endswith(suffix):
            continue
        stem = form[:-len(suffix)]
        if not stem:
            continue
        # A bare -r plural/present and short weak past -dde attach
        # to a vowel-final stem; reject accidental consonant stripping.
        if suffix in ("r", "dde") and stem[-1] not in _VOWELS:
            continue
        for addition in additions:
            lemma = stem + addition
            if lexicon.get(lemma) == pos:
                yield lemma, pos, features
                # Vowel-final nouns also admit the -n indefinite-plural
                # class. Gender is unavailable, so keep both readings.
                if pos == "noun" and suffix == "n" and lemma[-1] in _VOWELS:
                    yield lemma, pos, _NOM


def inflection_candidates(form: str, lexicon: Mapping[str, str]):
    """Task-projected number/definiteness/tense/degree, not full tags."""
    yield from _match(form, lexicon, "noun", _NOUN)
    yield from _match(form, lexicon, "verb", _VERB)
    yield from _match(form, lexicon, "adjective", _ADJECTIVE)

    # A genitive marker follows the inflected noun. Bare citation spelling
    # can also be a zero plural, so do not guess number on the bare form.
    # Case itself is deliberately omitted from this projected feature task.
    if len(form) > 1 and form.endswith("s"):
        stem = form[:-1]
        if lexicon.get(stem) == "noun":
            yield stem, "noun", _INDEF
        yield from _match(stem, lexicon, "noun", _NOUN)
        # Passive -s on an attested productive tense spelling. No
        # automatic finite-tense claim for an infinitive followed by -s.
        yield from _match(stem, lexicon, "verb", _VERB)
        for suffix, additions in (("es", ("a", "e")), ("s", ("a", "e"))):
            if form.endswith(suffix) and len(form) > len(suffix):
                root = form[:-len(suffix)]
                for addition in additions:
                    base = root + addition
                    if lexicon.get(base) == "verb":
                        yield base, "verb", _PRESENT


# Additional productive word-formation rules require independent citation
# POS evidence for the derived form. Short suffixes (-a) are especially
# ambiguous; never select them from spelling alone. The older suffix sets
# keep their original unknown-target behavior, but known targets are
# checked against the declared output POS.
_EXTRA_DERIVATIONS = (
    ("ing", ("verb",), ("noun",), ("", "a", "e")),
    ("else", ("verb",), ("noun",), ("", "a", "e")),
    ("nad", ("verb", "adjective"), ("noun",), ("", "a", "e")),
    ("dom", ("noun", "adjective"), ("noun",), ("",)),
    ("eri", ("noun", "verb"), ("noun",), ("", "a", "e")),
    ("ism", ("noun", "adjective"), ("noun",), ("",)),
    ("ist", ("noun", "adjective"), ("noun",), ("",)),
    ("itet", ("adjective",), ("noun",), ("",)),
    ("isk", ("noun",), ("adjective",), ("", "a")),
    ("sk", ("noun",), ("adjective",), ("",)),
    ("lig", ("noun", "verb", "adjective"), ("adjective",), ("", "a", "e")),
    ("aktig", ("noun", "adjective"), ("adjective",), ("",)),
    ("sam", ("noun", "verb"), ("adjective",), ("", "a")),
    ("full", ("noun",), ("adjective",), ("",)),
    ("mässig", ("noun",), ("adjective",), ("",)),
    ("a", ("noun", "adjective"), ("verb",), ("",)),
    ("era", ("noun", "adjective"), ("verb",), ("",)),
    ("isera", ("noun", "adjective"), ("verb",), ("",)),
)
_LEGACY_OUTPUT = {
    "ning": ("noun",), "het": ("noun",), "skap": ("noun",),
    "ande": ("noun", "adjective"), "ende": ("noun", "adjective"),
    "bar": ("adjective",), "are": ("noun",),
    "lös": ("adjective",), "ig": ("adjective",),
}


def derivation_candidates(form: str, lexicon: Mapping[str, str], legacy_rules):
    target = lexicon.get(form)
    # Legacy rules have POS evidence on the base, and the known derived
    # citation's POS is a consistency check, not a derivation answer.
    for suffix, bases, additions in legacy_rules:
        if target is not None and target not in _LEGACY_OUTPUT[suffix]:
            continue
        if not form.endswith(suffix) or len(form) <= len(suffix):
            continue
        stem = form[:-len(suffix)]
        for addition in additions:
            base = stem + addition
            pos = lexicon.get(base)
            if pos in bases:
                yield base, pos, (("derivational_suffix", suffix),)
    for suffix, bases, targets, additions in _EXTRA_DERIVATIONS:
        if target not in targets or not form.endswith(suffix) or len(form) <= len(suffix):
            continue
        stem = form[:-len(suffix)]
        for addition in additions:
            base = stem + addition
            pos = lexicon.get(base)
            if pos in bases:
                yield base, pos, (("derivational_suffix", suffix),)
