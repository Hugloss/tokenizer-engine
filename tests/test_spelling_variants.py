"""Spelling candidates are reusable lexical evidence, not identity inference."""
import unittest
from unittest.mock import Mock

from tokenizer_engine.spelling_variants import (
    SpellingVariantIndex, VariantKey, swedish_variant_keys,
)
from tokenizer_engine.utf8 import decode_utf8, encode_utf8


class SpellingVariantTests(unittest.TestCase):
    def make(self, forms, **kwargs):
        return SpellingVariantIndex(forms, key_builder=swedish_variant_keys, **kwargs)

    def test_requested_variants(self):
        index = self.make(["Örnar", "Växthuset"])
        for word, target in [("Öhrnar", "Örnar"), ("W3xthuset", "Växthuset"),
                             ("Vexthuset", "Växthuset")]:
            with self.subTest(word=word):
                result = index.lookup(word)
                self.assertEqual(result.original, word)
                self.assertEqual(result.reason, "heuristic_only")
                self.assertIsNone(result.trusted_form)
                self.assertEqual(result.candidates[0].form, target)

    def test_exact_distinct_names(self):
        index = self.make(["Örnar", "Öhrnar", "Växthuset", "Vexthuset", "W3xthuset"])
        for word in ("Örnar", "Öhrnar", "Växthuset", "Vexthuset", "W3xthuset"):
            result = index.lookup(word)
            self.assertEqual(result.trusted_form, word)
            self.assertEqual(result.candidates[0].form, word)
            self.assertGreater(result.total_candidates, 1)

    def test_explanation_contains_both_rule_traces(self):
        result = self.make(["Växthuset"]).lookup("W3xthuset")
        evidence = result.candidates[0].evidence[0]
        self.assertEqual(evidence.channel, "loose_sound")
        self.assertIn("interior_3_to_e", evidence.query_edits)
        self.assertIn("w_to_v", evidence.query_edits)
        self.assertIn("ä_to_e", evidence.vocabulary_edits)

    def test_true_word_collisions_do_not_merge(self):
        index = self.make(["hjul", "jul", "värk", "verk"])
        self.assertEqual(index.lookup("hjul").trusted_form, "hjul")
        self.assertEqual(index.lookup("jul").trusted_form, "jul")
        r = index.lookup("wärk")
        self.assertIsNone(r.trusted_form)
        self.assertEqual({c.form for c in r.candidates}, {"värk", "verk"})

    def test_ambiguous_alias_never_trusted_even_truncated(self):
        index = self.make(["värk", "verk"], reviewed_aliases=[
            ("alternativ", "värk"), ("alternativ", "verk")])
        r = index.lookup("alternativ", max_candidates=1)
        self.assertTrue(r.truncated)
        self.assertEqual(r.total_candidates, 2)
        self.assertEqual(r.reason, "ambiguous_alias")
        self.assertIsNone(r.trusted_form)

    def test_alias_exact_conflict(self):
        index = self.make(["hjul", "jul"], reviewed_aliases=[("hjul", "jul")])
        self.assertEqual(index.lookup("hjul").trusted_form, "hjul")
        self.assertEqual(index.lookup("HJUL").trusted_form, "hjul")

    def test_reviewed_alias_and_no_inferred_transitivity(self):
        index = self.make(["Växthuset"], reviewed_aliases=[("grönhus-special", "Växthuset")])
        r = index.lookup("GRÖNHUS-SPECIAL")
        self.assertEqual(r.trusted_form, "Växthuset")
        self.assertEqual(r.reason, "reviewed_alias")
        self.assertIsNone(index.lookup("W3xthuset").trusted_form)
        self.assertEqual(index.lookup("grönhus-specialx").total_candidates, 0)
        with self.assertRaises(ValueError):
            self.make(["Växthuset"], reviewed_aliases=[("x", "nonexistent")])

    def test_nfc_preserves_original_utf8(self):
        index = self.make(["Örnar"])
        word = "O\u0308rnar"
        result = index.lookup(word)
        self.assertEqual(result.trusted_form, "Örnar")
        self.assertEqual(result.original, word)
        self.assertEqual(decode_utf8(encode_utf8(result.original).ids), word)
        self.assertNotEqual(encode_utf8(word).ids, encode_utf8("Örnar").ids)

    def test_case_exact_and_collision(self):
        index = self.make(["mF", "MF"])
        self.assertEqual(index.lookup("mF").trusted_form, "mF")
        self.assertEqual(index.lookup("MF").trusted_form, "MF")
        self.assertEqual(index.lookup("mf").reason, "ambiguous_normalized")
        self.assertIsNone(index.lookup("mf").trusted_form)
        self.assertEqual(self.make(["mF"], fold_case=False).lookup("MF").total_candidates, 0)

    def test_identifiers_and_mixed_scripts(self):
        index = self.make(["Växthuset", "M8", "SKF-6205", "AB123", "3M", "X3", "B3L", "verk"])
        for word in ("M8", "SKF-6205", "AB123", "3M", "X3", "B3L"):
            self.assertEqual(index.lookup(word).trusted_form, word)
            self.assertEqual(index.lookup(word).total_candidates, 1)
        for word in ("M80", "SKF-6206", "AB124", "4M", "X4", "B3M", "wеrk", "W33xthuset"):
            self.assertEqual(index.lookup(word).total_candidates, 0)

    def test_orthography_generalizes_to_other_authored_words(self):
        index = self.make(["vem", "livet", "kvarn", "gott", "rör"])
        for query, target in (("hvem", "vem"), ("lifvet", "livet"), ("qvarn", "kvarn"),
                              ("godt", "gott"), ("röhr", "rör")):
            self.assertEqual(index.lookup(query).candidates[0].form, target)
            self.assertIsNone(index.lookup(query).trusted_form)

    def test_missing_diacritic_not_silently_removed(self):
        index = self.make(["Örnar"])
        self.assertEqual(index.lookup("ornar").total_candidates, 0)

    def test_generic_index_with_no_language_profile(self):
        index = SpellingVariantIndex(["Örnar"], reviewed_aliases=[("variant", "Örnar")])
        self.assertEqual(index.lookup("Öhrnar").total_candidates, 0)
        self.assertEqual(index.lookup("variant").trusted_form, "Örnar")

    def test_custom_key_builder_and_one_pass_reuse(self):
        def key(word):
            return (VariantKey("custom", word.replace("-", ""), 10),)
        builder = Mock(side_effect=key)
        index = SpellingVariantIndex(iter(["alpha-beta", "gamma", "gamma"]), key_builder=builder)
        self.assertEqual(builder.call_count, 2)
        self.assertEqual(index.lookup("alphabeta").candidates[0].form, "alpha-beta")
        self.assertEqual(builder.call_count, 3)
        index.lookup("gamma")
        self.assertEqual(builder.call_count, 4)

    def test_deterministic_ranking_and_caps(self):
        forms = ["värk", "verk", "wärk"]
        first = self.make(forms).lookup("wärk", max_candidates=1)
        second = self.make(reversed(forms)).lookup("wärk", max_candidates=1)
        self.assertEqual(first, second)
        self.assertEqual(first.trusted_form, "wärk")
        self.assertEqual(first.candidates[0].form, "wärk")
        self.assertTrue(first.truncated)

    def test_invalid_budget_tokens_and_builder(self):
        with self.assertRaises(ValueError):
            self.make(["a", "b"], max_vocabulary=1)
        with self.assertRaises(ValueError):
            self.make(["a"], max_token_chars=True)
        with self.assertRaises(ValueError):
            self.make("word")
        with self.assertRaises(ValueError):
            self.make([])
        with self.assertRaises(ValueError):
            self.make(["abc"], reviewed_aliases=[("a", "abc"), ("b", "abc")], max_aliases=1)
        index = self.make(["known"])
        for query in ("", "word word", "\x00", "\ud800", "x" * 129):
            with self.subTest(query=repr(query)), self.assertRaises(ValueError):
                index.lookup(query)
        with self.assertRaises(ValueError):
            index.lookup("known", max_candidates=0)
        with self.assertRaises(ValueError):
            SpellingVariantIndex(["a"], key_builder=lambda w: (VariantKey("x", w, 1),))
        with self.assertRaises(ValueError):
            SpellingVariantIndex(["a"], key_builder=lambda w: (VariantKey("x", w, 10),) * 2)


if __name__ == "__main__":
    unittest.main()
