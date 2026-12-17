import unittest
from tokenizer_engine.compounds import CompoundTokenizer
from .inflection import ReviewedHeadForms, supported_hypotheses

class InflectionTests(unittest.TestCase):
    def setUp(self):
        self.forms = ReviewedHeadForms([("vägar", "väg"), ("vägarna", "väg"),
                                        ("luckor", "lucka")])
        self.splitter = CompoundTokenizer({"skog": 100, "väg": 100,
                                           "tak": 100, "lucka": 100})

    def test_supported(self):
        for word, expected in (("skogsvägar", "skogsväg"),
                               ("skogsvägarna", "skogsväg"),
                               ("takluckor", "taklucka"),
                               ("skogsva\u0308gar", "skogsväg")):
            with self.subTest(word=word):
                result = supported_hypotheses(word, self.forms, self.splitter)
                self.assertEqual([x.proposed_word for x in result], [expected])

    def test_unsupported(self):
        for word in ("vägar", "zorfelvägar", "skogsväg", "skogsvägarnares"):
            self.assertEqual(supported_hypotheses(word, self.forms, self.splitter), ())

    def test_ambiguous_forms(self):
        forms = ReviewedHeadForms([("former", "form"), ("former", "forma"),
                                   ("former", "form")])
        self.assertEqual({x.lemma for x in forms.propose("gjutformer")},
                         {"form", "forma"})

    def test_invalid_forms(self):
        for word in ("", "a b", "a3"):
            with self.assertRaises(ValueError):
                ReviewedHeadForms([(word, "väg")])
