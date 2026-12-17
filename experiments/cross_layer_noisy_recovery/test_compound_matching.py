import unittest
from tokenizer_engine.compounds import CompoundTokenizer
from .compound_matching import features, predict_compound
from .inflection import ReviewedHeadForms
from .inputs import InferenceInput

class CompoundMatchingTests(unittest.TestCase):
    def setUp(self):
        self.splitter = CompoundTokenizer({"skog": 100, "väg": 100})
        self.forms = ReviewedHeadForms([("vägar", "väg")])
        self.labels = {"road": "väg", "forest": "skog"}

    def test_head_vs_components(self):
        source = InferenceInput("skogsväg")
        self.assertEqual(predict_compound(source, self.labels, self.splitter), "road")
        self.assertIsNone(predict_compound(source, self.labels, self.splitter,
                                           mode="components"))

    def test_inflection_opt_in(self):
        source = InferenceInput("skogsvägar")
        self.assertIsNone(predict_compound(source, self.labels, self.splitter,
                                          head_forms=self.forms))
        self.assertEqual(predict_compound(source, self.labels, self.splitter,
                                         head_forms=self.forms,
                                         mode="inflected_heads"), "road")

    def test_unknown_and_whole_word_competition(self):
        self.assertIsNone(predict_compound(InferenceInput("zorfel"),
                                          self.labels, self.splitter))
        splitter = CompoundTokenizer({"skog": 100, "väg": 100, "skogsväg": 100})
        self.assertEqual(features(InferenceInput("skogsväg"), splitter),
                         frozenset({"skogsväg"}))
