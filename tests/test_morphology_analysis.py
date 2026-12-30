"""Authored C7/C8 fixtures for morphology_analysis.

Caller-lexicon mechanism controls only. No gold accuracy, no
real-Swedish generalization claim: the lexicon below is authored
for these tests, and gold gates live in the C7/C8 issues.
"""
import unittest

from tokenizer_engine.contract import SourceText
from tokenizer_engine.morphology_analysis import (
    Lexeme, MorphologyAnalyzer)


def analyzer():
    return MorphologyAnalyzer({
        "hus": "noun", "flicka": "noun", "pojke": "noun",
        "tillverka": "verb", "arbeta": "verb", "laga": "verb",
        "läsa": "verb", "snabb": "adjective", "vän": "noun",
        "bok": "noun", "man": "noun",
    })


class InflectionTests(unittest.TestCase):
    def setUp(self):
        self.analyzer = analyzer()

    def test_noun_definite_and_plural_features(self):
        result = self.analyzer.analyze("huset")
        self.assertEqual(len(result.relations), 1)
        relation = result.relations[0]
        self.assertEqual(relation.kind, "inflection")
        self.assertEqual(relation.target.lemma, "hus")
        # -et/-en record definiteness only: the suffix alone does
        # not determine number (boken vs husen both take -en).
        self.assertEqual(relation.features,
                         (("definiteness", "definite"),))
        self.assertTrue(relation.meaning_equivalence)

        plural = self.analyzer.analyze("husen")
        self.assertEqual(len(plural.relations), 1)
        self.assertEqual(plural.relations[0].target.lemma, "hus")
        self.assertEqual(plural.relations[0].features,
                         (("definiteness", "definite"),))

    def test_drop_final_vowel_plurals(self):
        for form in ("flickor", "flickorna", "pojkar", "pojkarna"):
            with self.subTest(form=form):
                result = self.analyzer.analyze(form)
                self.assertEqual(len(result.relations), 1, result)
                self.assertEqual(result.relations[0].target.lemma,
                                 "flicka" if "flick" in form else "pojke")

    def test_verb_present_and_past(self):
        present = self.analyzer.analyze("lagar")
        self.assertEqual(present.relations[0].target.lemma, "laga")
        self.assertEqual(present.relations[0].features, (("tense", "present"),))
        past = self.analyzer.analyze("arbetade")
        self.assertEqual(past.relations[0].target.lemma, "arbeta")
        self.assertEqual(past.relations[0].features, (("tense", "past"),))

    def test_adjective_comparative(self):
        result = self.analyzer.analyze("snabbare")
        self.assertEqual(result.relations[0].target.lemma, "snabb")
        self.assertEqual(result.relations[0].features,
                         (("degree", "comparative"),))

    def test_adjective_superlative(self):
        result = self.analyzer.analyze("snabbast")
        self.assertEqual(result.relations[0].target.lemma, "snabb")
        self.assertEqual(result.relations[0].features,
                         (("degree", "superlative"),))

    def test_stem_vowel_change_abstains(self):
        # bok/böcker and man/män change the stem vowel; the bounded
        # inventory must abstain rather than guess.
        self.assertTrue(self.analyzer.analyze("böcker").unknown)
        self.assertTrue(self.analyzer.analyze("män").unknown)

    def test_unknown_form_abstains(self):
        self.assertTrue(self.analyzer.analyze("okäntord").unknown)
        self.assertEqual(self.analyzer.annotations("okäntord"), ())


class ExplicitParadigmTests(unittest.TestCase):
    def setUp(self):
        self.analyzer = MorphologyAnalyzer(
            {"bok": "noun", "man": "noun", "springa": "verb"},
            paradigms={
                "bok": {"böcker": (("number", "plural"),)},
                "man": {"män": (("number", "plural"),)},
                "springa": {"sprang": (("tense", "past"),)},
            })

    def test_irregulars_resolve_from_attested_forms(self):
        for form, lemma, features in (
                ("böcker", "bok", (("number", "plural"),)),
                ("män", "man", (("number", "plural"),)),
                ("sprang", "springa", (("tense", "past"),))):
            with self.subTest(form=form):
                result = self.analyzer.analyze(form)
                self.assertEqual(len(result.relations), 1, result)
                relation = result.relations[0]
                self.assertEqual(relation.kind, "inflection")
                self.assertEqual(relation.target.lemma, lemma)
                self.assertEqual(relation.features, features)

    def test_attested_form_outranks_suffix_rules(self):
        # "husen" by suffix rules records only definiteness; an
        # attested paradigm supplies the full feature set instead.
        morph = MorphologyAnalyzer(
            {"hus": "noun"},
            paradigms={"hus": {"husen": (("definiteness", "definite"),
                                         ("number", "plural"))}})
        result = morph.analyze("husen")
        self.assertEqual(len(result.relations), 1)
        self.assertEqual(result.relations[0].features,
                         (("definiteness", "definite"),
                          ("number", "plural")))

    def test_citation_form_can_also_be_an_explicit_inflection(self):
        analyzer = MorphologyAnalyzer(
            {"lagar": "noun", "laga": "verb"},
            paradigms={"laga": {"lagar": (("tense", "present"),)}})
        readings = analyzer.analyze("lagar")
        self.assertTrue(readings.ambiguous)
        self.assertEqual({(r.target.lemma, r.kind) for r in readings.relations},
                         {("lagar", "lemma_of"), ("laga", "inflection")})

    def test_competing_derivations_and_no_unlicensed_substitution(self):
        analyzer = MorphologyAnalyzer({"läs": "verb", "läsa": "verb", "tak": "noun"})
        self.assertEqual({r.target.lemma for r in analyzer.analyze("läsbar").relations},
                         {"läs", "läsa"})
        self.assertTrue(analyzer.analyze("tagig").unknown)

    def test_paradigm_validation(self):
        with self.assertRaisesRegex(ValueError, "not in the lexicon"):
            MorphologyAnalyzer({"hus": "noun"},
                               paradigms={"okänd": {"okända": (("number", "plural"),)}})
        with self.assertRaisesRegex(ValueError, "must differ"):
            MorphologyAnalyzer({"hus": "noun"},
                               paradigms={"hus": {"hus": (("number", "plural"),)}})
        with self.assertRaisesRegex(ValueError, "grammatical"):
            MorphologyAnalyzer({"hus": "noun"},
                               paradigms={"hus": {"husen": (("linker", "s"),)}})


class FalseMergeGuardTests(unittest.TestCase):
    def test_known_lexeme_is_not_merged_into_another(self):
        # "läsare" is a lexeme in its own right here; derivation
        # from läsa must not fire.
        morph = MorphologyAnalyzer({"läsa": "verb", "läsare": "noun"})
        result = morph.analyze("läsare")
        self.assertEqual(len(result.relations), 1)
        self.assertEqual(result.relations[0].kind, "lemma_of")
        self.assertEqual(result.relations[0].target.lemma, "läsare")

    def test_exact_lemma_short_circuits(self):
        result = analyzer().analyze("hus")
        self.assertEqual(len(result.relations), 1)
        self.assertEqual(result.relations[0].kind, "lemma_of")

    def test_ambiguity_is_returned_not_resolved(self):
        # "lagar" is both a verb present (laga) and, if a noun
        # lemma "lag" existed, a plural. With both lexemes present
        # both hypotheses must survive.
        morph = MorphologyAnalyzer({"laga": "verb", "lag": "noun"})
        result = morph.analyze("lagar")
        self.assertTrue(result.ambiguous)
        self.assertEqual({r.target.lemma for r in result.relations},
                         {"laga", "lag"})

    def test_lexeme_pos_validation(self):
        with self.assertRaises(ValueError):
            Lexeme("hus", "particle")
        with self.assertRaises(ValueError):
            MorphologyAnalyzer([Lexeme("hus", "noun"), Lexeme("hus", "verb")])


class DerivationTests(unittest.TestCase):
    def setUp(self):
        self.analyzer = analyzer()

    def test_ning_from_verb_infinitive(self):
        result = self.analyzer.analyze("tillverkning")
        self.assertEqual(len(result.relations), 1)
        relation = result.relations[0]
        self.assertEqual(relation.kind, "derivation")
        self.assertEqual(relation.target.lemma, "tillverka")
        # New lexeme: its own lemma is the surface.
        self.assertEqual(relation.source.lemma, "tillverkning")
        self.assertEqual(relation.features,
                         (("derivational_suffix", "ning"),))
        self.assertFalse(relation.meaning_equivalence)
        self.assertEqual(relation.to_relation_assertion().kind, "derivational")

    def test_other_derivational_suffixes(self):
        cases = {
            "snabbhet": ("snabb", "het"),
            "vänskap": ("vän", "skap"),
            "arbetande": ("arbeta", "ande"),
            "läsbar": ("läsa", "bar"),
            "läsare": ("läsa", "are"),
        }
        for form, (base, suffix) in cases.items():
            with self.subTest(form=form):
                result = self.analyzer.analyze(form)
                self.assertEqual(len(result.relations), 1, result)
                self.assertEqual(result.relations[0].kind, "derivation")
                self.assertEqual(result.relations[0].target.lemma, base)
                self.assertEqual(result.relations[0].features,
                                 (("derivational_suffix", suffix),))
                self.assertFalse(result.relations[0].meaning_equivalence)

    def test_noun_based_adjective_derivations(self):
        morph = MorphologyAnalyzer({"vikt": "noun", "hjälp": "noun"})
        for form, base, suffix in (
                ("viktig", "vikt", "ig"),
                ("hjälplös", "hjälp", "lös")):
            with self.subTest(form=form):
                result = morph.analyze(form)
                self.assertEqual(len(result.relations), 1, result)
                self.assertEqual(result.relations[0].kind, "derivation")
                self.assertEqual(result.relations[0].target.lemma, base)
                self.assertEqual(result.relations[0].features,
                                 (("derivational_suffix", suffix),))

    def test_derivation_needs_exact_base(self):
        # "snabbhet" with snabb absent must abstain, not guess.
        morph = MorphologyAnalyzer({"hus": "noun"})
        self.assertTrue(morph.analyze("snabbhet").unknown)

    def test_annotations_emit_contract_spans(self):
        annotations = self.analyzer.annotations("tillverkning")
        self.assertEqual(len(annotations), 1)
        annotation = annotations[0]
        self.assertEqual(annotation.kind, "lemma")
        self.assertEqual(annotation.label, "tillverka")
        source = SourceText("tillverkning")
        self.assertEqual(annotation.span.surface(source), "tillverkning")
        annotation.validate(source)

    def test_derivation_split_rate_on_authored_fixtures(self):
        # Split guard, authored only: every authored derivation
        # fixture yields exactly one derivation relation and no
        # inflection/lemma_of relation, i.e. derivations are not
        # split into (or merged as) inflections of the base.
        for form in ("tillverkning", "snabbhet", "vänskap",
                     "arbetande", "läsbar", "läsare"):
            result = self.analyzer.analyze(form)
            self.assertEqual([r.kind for r in result.relations],
                             ["derivation"], form)


class AuthoredAccuracyTests(unittest.TestCase):
    """Authored-fixture measurement only -- NOT gold accuracy.

    The fixture set below was written with the analyzer in view;
    a perfect score here proves the mechanisms fire as designed,
    nothing about held-out Swedish. Gold gates stay in #158/#159.
    """

    # (form, expected unique target lemma, or None for abstention)
    FIXTURES = (
        ("huset", "hus"), ("husen", "hus"), ("hus", "hus"),
        ("flickor", "flicka"), ("flickorna", "flicka"),
        ("pojkar", "pojke"), ("pojkarna", "pojke"),
        ("lagar", "laga"), ("arbetade", "arbeta"),
        ("snabbare", "snabb"), ("snabbast", "snabb"),
        ("tillverkning", "tillverka"), ("snabbhet", "snabb"),
        ("vänskap", "vän"), ("arbetande", "arbeta"),
        ("läsbar", "läsa"), ("läsare", "läsa"),
        ("böcker", None), ("män", None), ("okäntord", None),
    )

    def test_authored_fixture_accuracy_and_abstention(self):
        morph = MorphologyAnalyzer({
            "hus": "noun", "flicka": "noun", "pojke": "noun",
            "tillverka": "verb", "arbeta": "verb", "laga": "verb",
            "läsa": "verb", "snabb": "adjective", "vän": "noun",
            "bok": "noun", "man": "noun"})
        misses = []
        for form, expected in self.FIXTURES:
            result = morph.analyze(form)
            if expected is None:
                if not result.unknown:
                    misses.append((form, "expected abstention"))
            elif len(result.relations) != 1 or \
                    result.relations[0].target.lemma != expected:
                misses.append((form, expected, result.relations))
        self.assertEqual(misses, [])
        # False-merge rate on distinct-lexeme pairs: a surface that
        # is itself a lexeme must never resolve to another lemma.
        for surface in ("hus", "flicka", "tillverka", "snabb"):
            result = morph.analyze(surface)
            self.assertEqual(
                [r.target.lemma for r in result.relations], [surface])


if __name__ == "__main__":
    unittest.main()


class TaskQueryTests(unittest.TestCase):
    def test_derivation_query_never_overrides_distinct_lexeme_identity(self):
        morph = MorphologyAnalyzer({"läsa": "verb", "läsare": "noun"})
        for result in (morph.analyze("läsare"), morph.analyze_inflection("läsare")):
            self.assertEqual(result.relations[0].kind, "lemma_of")
            self.assertEqual(result.relations[0].target.lemma, "läsare")
        derivation = morph.analyze_derivation("läsare")
        self.assertEqual(len(derivation.relations), 1)
        relation = derivation.relations[0]
        self.assertEqual((relation.kind, relation.source.lemma, relation.target.lemma),
                         ("derivation", "läsare", "läsa"))
        self.assertFalse(relation.meaning_equivalence)

    def test_task_queries_do_not_guess_missing_base_or_resolve_competing_bases(self):
        morph = MorphologyAnalyzer({"läs": "verb", "läsa": "verb", "lag": "noun", "laga": "verb"})
        self.assertTrue(morph.analyze_inflection("läsbar").unknown)
        self.assertTrue(morph.analyze_derivation("läsbar").ambiguous)
        self.assertTrue(morph.analyze_inflection("lagar").ambiguous)
        self.assertTrue(morph.analyze_derivation("lagar").unknown)
        self.assertEqual(morph.analyze("läsbar"), morph.analyze_derivation("läsbar"))

    def test_explicit_paradigm_remains_authoritative_for_inflection(self):
        morph = MorphologyAnalyzer({"bok": "noun"}, paradigms={
            "bok": {"böcker": (("number", "plural"),)}})
        self.assertEqual(morph.analyze_inflection("böcker"), morph.analyze("böcker"))
        self.assertTrue(morph.analyze_derivation("böcker").unknown)
