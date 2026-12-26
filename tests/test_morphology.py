"""Authored C6 schema fixtures. No lemmatization accuracy claim."""
import unittest

from tokenizer_engine.morphology import (
    FormRef, MorphAnalysis, MorphRelation)


def rel(source, slemma, target, tlemma, kind, **kw):
    return MorphRelation(FormRef(source, slemma), FormRef(target, tlemma),
                         kind, **kw)


class MorphologySchemaTests(unittest.TestCase):
    def test_feature_evidence_is_frozen_before_validation(self):
        features = [["number", "plural"]]
        relation = rel("hus", "hus", "hus", "hus", "inflection", features=features)
        candidates = [relation]
        analysis = MorphAnalysis("hus", candidates)
        features[0][1] = "singular"
        candidates.clear()
        self.assertFalse(analysis.unknown)
        self.assertFalse(analysis.ambiguous)
        self.assertEqual(relation.features, (("number", "plural"),))

    def test_invalid_unicode_cannot_reach_contract_export(self):
        with self.assertRaises(ValueError):
            FormRef("hus\ud800", "hus")

    def test_ambiguity_includes_feature_alternatives(self):
        def form(number):
            return rel("hus", "hus", "hus", "hus", "inflection",
                       features=(("number", number),))
        a, b = form("singular"), form("plural")
        self.assertTrue(MorphAnalysis("hus", (a, b)).ambiguous)
        self.assertFalse(MorphAnalysis("hus", (a, a)).ambiguous)

    def test_inflection_requires_grammatical_evidence_for_one_lexeme(self):
        with self.assertRaises(ValueError):
            rel("hus", "hus", "hus", "hus", "inflection", features=(("linker", "s"),))
        with self.assertRaises(ValueError):
            MorphRelation(FormRef("hus", "hus", "noun"), FormRef("hus", "hus", "verb"),
                          "inflection", (("number", "plural"),), True)

    def test_inflection_same_lexeme_may_be_equivalent(self):
        relation = rel("husen", "hus", "hus", "hus", "inflection",
                       features=(("definiteness", "definite"),
                                 ("number", "plural")),
                       meaning_equivalence=True)
        self.assertEqual(relation.to_relation_assertion().kind, "inflection")
        self.assertFalse(relation.to_relation_assertion().is_registered)

    def test_derivation_never_meaning_equivalent(self):
        relation = rel("tillverkning", "tillverkning",
                       "tillverka", "tillverka", "derivation",
                       features=(("derivational_suffix", "ning"),))
        self.assertEqual(relation.to_relation_assertion().kind,
                         "derivational")
        self.assertTrue(relation.to_relation_assertion().is_registered)
        with self.assertRaisesRegex(ValueError, "meaning equivalence"):
            rel("tillverkning", "tillverkning", "tillverka", "tillverka",
                "derivation", meaning_equivalence=True)

    def test_stem_sharing_is_not_a_relation(self):
        with self.assertRaisesRegex(ValueError, "stem sharing"):
            rel("skogs", "skog", "skog", "skog", "stem_sharing")

    def test_inflection_requires_same_lemma_and_features(self):
        with self.assertRaises(ValueError):
            rel("husen", "hus", "hem", "hem", "inflection",
                features=(("number", "plural"),))
        with self.assertRaises(ValueError):
            rel("husen", "hus", "hus", "hus", "inflection")

    def test_lemma_of_direction(self):
        rel("sprang", "springa", "springa", "springa", "lemma_of")
        with self.assertRaises(ValueError):
            rel("springa", "springa", "sprang", "springa", "lemma_of")

    def test_ambiguity_is_represented_not_resolved(self):
        analysis = MorphAnalysis("bank", (
            rel("bank", "bank", "bank", "bank", "lemma_of"),
            MorphRelation(FormRef("bank", "banka", "verb"),
                          FormRef("banka", "banka", "verb"), "lemma_of"),
        ))
        self.assertTrue(analysis.ambiguous)
        self.assertFalse(analysis.unknown)
        self.assertTrue(MorphAnalysis("okäntord").unknown)

    def test_unknown_feature_key_rejected(self):
        with self.assertRaisesRegex(ValueError, "unknown feature"):
            rel("husen", "hus", "hus", "hus", "inflection",
                features=(("vibes", "cozy"),))


if __name__ == "__main__":
    unittest.main()
