"""Author-created checks, not a source cohort or accuracy benchmark."""
import unittest
from tokenizer_engine.morphology_analysis import MorphologyAnalyzer


class ProductiveRuleTests(unittest.TestCase):
    def analyzer(self, entries):
        return MorphologyAnalyzer(entries, rule_profile="productive")

    def test_plural_indefinite_and_genitive(self):
        morph = self.analyzer({"fikt": "noun"})
        for form in ("fiktar", "fiktars"):
            result = morph.analyze_inflection(form)
            self.assertFalse(result.ambiguous)
            self.assertEqual(result.relations[0].target.lemma, "fikt")
            self.assertEqual(result.relations[0].features,
                             (("definiteness", "indefinite"), ("number", "plural")))
        self.assertEqual(morph.analyze_inflection("fikts").relations[0].features,
                         (("definiteness", "indefinite"),))

    def test_definite_number_requires_suffix_evidence(self):
        morph = self.analyzer({"fikt": "noun"})
        self.assertEqual(morph.analyze_inflection("fiktet").relations[0].features,
                         (("definiteness", "definite"), ("number", "singular")))
        self.assertEqual(morph.analyze_inflection("fikten").relations[0].features,
                         (("definiteness", "definite"),))

    def test_verb_present_and_past(self):
        morph = self.analyzer({"loma": "verb"})
        for form, tense in (("lomar", "present"), ("lomer", "present"),
                            ("lomade", "past"), ("lomades", "past")):
            result = morph.analyze_inflection(form)
            self.assertEqual(len(result.relations), 1)
            self.assertEqual(result.relations[0].target.lemma, "loma")
            self.assertEqual(result.relations[0].features, (("tense", tense),))

    def test_positive_and_superlative(self):
        morph = self.analyzer({"fikt": "adjective"})
        for form, degree in (("fikta", "positive"), ("fiktt", "positive"),
                             ("fiktaste", "superlative")):
            self.assertEqual(morph.analyze_inflection(form).relations[0].features,
                             (("degree", degree),))

    def test_derived_target_pos_gate_and_no_meaning_equivalence(self):
        morph = self.analyzer({"fikt": "noun", "fiktlig": "adjective",
                               "fikta": "verb", "fiktisk": "verb"})
        for form in ("fiktlig", "fikta"):
            relation = morph.analyze_derivation(form).relations[0]
            self.assertEqual(relation.target.lemma, "fikt")
            self.assertEqual(relation.source.lemma, form)
            self.assertFalse(relation.meaning_equivalence)
            self.assertEqual(morph.analyze_inflection(form).relations[0].kind, "lemma_of")
        self.assertTrue(morph.analyze_derivation("fiktisk").unknown)
        self.assertTrue(morph.analyze_derivation("fiktfull").unknown)

    def test_ambiguous_distinct_compatible_bases_not_resolved(self):
        morph = self.analyzer({"fikt": "noun", "fikte": "noun"})
        self.assertTrue(morph.analyze_inflection("fiktar").ambiguous)

    def test_default_preserves_bounded_and_invalid_rejected(self):
        entries = {"fikt": "noun"}
        self.assertEqual(MorphologyAnalyzer(entries).analyze_inflection("fiktar"),
                         MorphologyAnalyzer(entries, rule_profile="bounded").analyze_inflection("fiktar"))
        with self.assertRaises(ValueError):
            MorphologyAnalyzer(entries, rule_profile="unknown")
