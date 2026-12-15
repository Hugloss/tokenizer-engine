import unittest
from unittest.mock import patch

from tokenizer_engine.spelling_variants import SpellingVariantIndex
from tokenizer_engine.swedish_ascii_variants import swedish_ascii_variant_keys
from tokenizer_engine.variant_retrieval import LexicalToken, VariantRetrievalIndex
from tokenizer_engine.variant_source_support import VariantSourceSupportIndex


def word(value):
    return LexicalToken(value, "word")


def literal(value):
    return LexicalToken(value, "literal")


class SourceSupportTests(unittest.TestCase):
    def make(self, docs):
        retrieval = VariantRetrievalIndex(docs, key_builder=swedish_ascii_variant_keys)
        return retrieval, VariantSourceSupportIndex(retrieval)

    def test_exact_document_postings_and_zero_idf(self):
        _, i = self.make([[word("service"), word("hjul")],
                          [word("service"), word("jul")], [word("service"), word("hjul")]])
        self.assertEqual(i.postings[("word", "hjul")], (0, 2))
        r = i.prepare_query([word("service"), word("hjul"), word("hjul")])
        self.assertEqual(len(r.groups), 1)
        self.assertEqual(r.groups[0].document_indices, (0, 2))
        self.assertEqual(r.omissions[0].reason, "zero_idf")
        with self.assertRaises(TypeError):
            i.postings[("word", "x")] = (0,)

    def test_ambiguous_alternatives_union_one_source(self):
        _, i = self.make([[word("gärda")], [word("gårda")], [word("gårda"), word("gärda")]])
        r = i.prepare_query([word("garda")])
        self.assertEqual(len(r.groups), 1)
        g = r.groups[0]
        self.assertEqual(g.kind, "variant")
        self.assertEqual(len(g.targets), 2)
        self.assertEqual(g.document_indices, (0, 1, 2))

    def test_truncation_not_mistaken_for_unique_support(self):
        _, i = self.make([[word("gärda")], [word("gårda")]])
        r = i.prepare_query([word("garda")], max_candidates=1)
        self.assertFalse(r.groups)
        self.assertEqual(r.omissions[0].reason, "truncated_candidates")

    def test_known_targets_never_double_count(self):
        _, i = self.make([[word("växthuset")], [word("verkstad")]])
        r = i.prepare_query([word("växthuset"), word("w3xthuset")])
        self.assertEqual(len(r.groups), 1)
        self.assertEqual(r.groups[0].kind, "exact")
        self.assertEqual(r.omissions[0].reason, "no_independent_positive_target")

    def test_protected_literals(self):
        _, i = self.make([[literal("22mF"), word("växthuset")], [literal("22MF"), literal("w3xthuset")]])
        r = i.prepare_query([literal("22mF"), literal("22mf"), literal("w3xthuset")])
        self.assertEqual({g.source: g.document_indices for g in r.groups},
                         {("literal", "22mF"): (0,), ("literal", "w3xthuset"): (1,)})
        self.assertFalse(r.query.groups)

    def test_query_and_postings_reused(self):
        base, i = self.make([[word("växthuset"), word("service")],
                             [word("verkstad"), word("service")], [word("frakt")]])
        r = i.prepare_query([word("W3xthuset"), word("service")])
        with patch.object(SpellingVariantIndex, "lookup", side_effect=AssertionError("rescan")):
            self.assertGreater(base.score(r.query, 0, mode="ungated").score,
                               base.score(r.query, 1, mode="ungated").score)
            self.assertEqual(len(r.groups), 2)

    def test_exact_and_weak_sources_separate(self):
        _, i = self.make([[word("jul"), word("fest")], [word("hjul")], [word("verkstad")]])
        r = i.prepare_query([word("gjul"), word("fest")])
        self.assertEqual({g.source: g.document_indices for g in r.groups},
                         {("word", "fest"): (0,), ("word", "gjul"): (0, 1)})

    def test_invalid_fitted_index(self):
        with self.assertRaises(TypeError):
            VariantSourceSupportIndex([])
