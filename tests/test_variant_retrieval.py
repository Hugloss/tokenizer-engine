import unittest
from unittest.mock import patch

from tokenizer_engine.spelling_variants import SpellingVariantIndex
from tokenizer_engine.swedish_ascii_variants import swedish_ascii_variant_keys
from tokenizer_engine.variant_retrieval import LexicalToken, VariantRetrievalIndex


def word(value):
    return LexicalToken(value, "word")


def literal(value):
    return LexicalToken(value, "literal")


class VariantRetrievalTests(unittest.TestCase):
    def make(self, docs):
        return VariantRetrievalIndex(docs, key_builder=swedish_ascii_variant_keys)

    def test_context_disambiguates_tied_exact_docs(self):
        index = self.make([[word("service"), word("Växthuset")],
                           [word("service"), word("verkstad")],
                           [word("frakt")]])
        q = index.prepare_query([word("W3xthuset"), word("service")])
        self.assertEqual(index.score(q, 0, mode="exact").score, index.score(q, 1, mode="exact").score)
        self.assertGreater(index.score(q, 0).score, index.score(q, 1).score)
        self.assertEqual(index.score(q, 0).variant_matches[0].target, ("word", "växthuset"))
        self.assertEqual(q.original[0].surface, "W3xthuset")

    def test_unanchored_only_ungated_can_score(self):
        i = self.make([[word("Växthuset")], [word("verkstad")]])
        q = i.prepare_query([word("W3xthuset")])
        self.assertEqual(i.score(q, 0).score, 0)
        self.assertGreater(i.score(q, 0, mode="ungated").score, 0)

    def test_common_anchor_has_zero_idf(self):
        i = self.make([[word("service"), word("Växthuset")],
                       [word("service"), word("verkstad")]])
        q = i.prepare_query([word("W3xthuset"), word("service")])
        self.assertEqual(i.idf_weights[("word", "service")], 0)
        self.assertEqual(i.score(q, 0).variant_score, 0)

    def test_literal_namespaces_and_case(self):
        i = self.make([[literal("10mF"), word("växthuset")],
                       [literal("10MF"), literal("W3xthuset")]])
        q = i.prepare_query([literal("10mF")])
        self.assertGreater(i.score(q, 0).score, 0)
        self.assertEqual(i.score(q, 1).score, 0)
        q = i.prepare_query([literal("W3xthuset")])
        self.assertFalse(q.groups)
        self.assertGreater(i.score(q, 1).score, 0)
        self.assertEqual(i.score(q, 0, mode="ungated").score, 0)
        q = i.prepare_query([literal("10mf")])
        self.assertFalse(q.groups)
        self.assertFalse(q.exact_terms)

    def test_exact_known_word_never_expands(self):
        i = self.make([[word("hjul")], [word("jul")]])
        q = i.prepare_query([word("HJUL")])
        self.assertEqual(q.exact_terms, frozenset({("word", "hjul")}))
        self.assertFalse(q.groups)
        self.assertEqual(i.score(q, 1, mode="ungated").score, 0)

    def test_duplicate_sources_and_targets_not_counted(self):
        i = self.make([[word("växthuset")], [word("verk")]])
        q = i.prepare_query([word("W3xthuset"), word("Vexthuset"), word("W3xthuset")])
        r = i.score(q, 0, mode="ungated")
        self.assertEqual(len(r.variant_matches), 1)
        self.assertAlmostEqual(r.variant_score, i.idf_weights[("word", "växthuset")] * 0.5)
        q = i.prepare_query([word("Växthuset"), word("W3xthuset")])
        self.assertEqual(i.score(q, 0, mode="ungated").variant_score, 0)

    def test_ambiguous_source_single_contribution(self):
        i = self.make([[word("gårda"), word("gärda")], [word("verk")]])
        q = i.prepare_query([word("garda")])
        self.assertEqual(q.groups[0].total_candidates, 2)
        self.assertEqual(len(i.score(q, 0, mode="ungated").variant_matches), 1)

    def test_truncation_suppresses_group(self):
        i = self.make([[word("gårda"), word("gärda")], [word("verk")]])
        q = i.prepare_query([word("garda")], max_candidates=1)
        self.assertTrue(q.groups[0].truncated)
        self.assertEqual(i.score(q, 0, mode="ungated").score, 0)

    def test_fit_and_query_reuse(self):
        visits = []
        def stream():
            for values in (["service", "service", "växthuset"], ["verk"]):
                visits.append(values)
                yield (word(v) for v in values)
        i = self.make(stream())
        self.assertEqual(len(visits), 2)
        self.assertEqual(i.document_frequency[("word", "service")], 1)
        q = i.prepare_query([word("w3xthuset"), word("service")])
        with patch.object(SpellingVariantIndex, "lookup", side_effect=AssertionError("rescan")):
            for mode in ("exact", "contextual", "ungated"):
                i.score(q, 0, mode=mode)
                i.score(q, 1, mode=mode)
        self.assertNotIn(("word", "w3xthuset"), i.document_frequency)
        with self.assertRaises(TypeError):
            i.idf_weights[("word", "foo")] = 0.1

    def test_cross_index_and_invalid_arguments(self):
        i = self.make([[word("known")], [word("other")]])
        j = self.make([[word("known")]])
        q = i.prepare_query([word("known")])
        with self.assertRaises(ValueError):
            j.score(q, 0)
        for kwargs in ({"mode": "bad"}, {"variant_weight": float("nan")}, {"variant_weight": 2}):
            with self.assertRaises(ValueError):
                i.score(q, 0, **kwargs)
        with self.assertRaises(ValueError):
            i.score(q, -1)
        for bad in (LexicalToken("x", "bad"), word(""), word("two words"), literal("\ud800")):
            with self.assertRaises(ValueError):
                i.prepare_query([bad])
        with self.assertRaises(ValueError):
            VariantRetrievalIndex([[word("a"), word("b")]], max_tokens_per_document=1)
        with self.assertRaises(ValueError):
            VariantRetrievalIndex([[word("a"), word("b")]], max_vocabulary=1)
        with self.assertRaises(ValueError):
            VariantRetrievalIndex([])
