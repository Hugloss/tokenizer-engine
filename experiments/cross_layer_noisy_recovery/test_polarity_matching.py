import unittest
from tokenizer_engine.compounds import CompoundTokenizer
from .inputs import InferenceInput
from .inflection import ReviewedHeadForms
from .polarity_matching import polar_features, predict_polar

class PolarityMatchingTests(unittest.TestCase):
    def setUp(self):
        self.splitter = CompoundTokenizer({"tak": 100, "lucka": 100, "plåt": 100})
        self.forms = ReviewedHeadForms([("luckor", "lucka")])
        self.labels = {"hatch": "lucka", "sheet": "plåt"}

    def test_excluded_compound(self):
        source = InferenceInput("Vi levererar takluckor utan takplåt.")
        evidence = polar_features(source, self.splitter, head_forms=self.forms)
        self.assertIn("lucka", evidence.positive)
        self.assertIn("plåt", evidence.excluded)
        self.assertNotIn("plåt", evidence.positive)
        self.assertEqual(predict_polar(source, self.labels, self.splitter,
                                       head_forms=self.forms), "hatch")

    def test_conflicting_occurrences(self):
        source = InferenceInput("Takplåt. Inte takplåt.")
        evidence = polar_features(source, self.splitter)
        self.assertIn("plåt", evidence.positive & evidence.excluded)
        self.assertIsNone(predict_polar(source, self.labels, self.splitter))

    def test_exclusion_alone_not_positive(self):
        self.assertIsNone(predict_polar(InferenceInput("Utan takplåt."),
                                        self.labels, self.splitter))
