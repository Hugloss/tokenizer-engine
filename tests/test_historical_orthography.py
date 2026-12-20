import unittest

from tokenizer_engine.historical_orthography import HistoricalEvidence, HistoricalIndex


class HistoricalOrthographyTests(unittest.TestCase):
    def setUp(self):
        self.index = HistoricalIndex([
            HistoricalEvidence("hwar", "var", "sv", "spelling", "authored"),
            HistoricalEvidence("qvinna", "kvinna", "sv", "spelling", "authored"),
            HistoricalEvidence("baat", "båt", "nb", "spelling", "authored"),
            HistoricalEvidence("gingo", "gick", "sv", "inflection", "authored"),
            HistoricalEvidence("äfven", "även", "sv", "spelling", "authored"),
        ])

    def test_historical_spelling(self):
        self.assertEqual(self.index.analyze("Hwar", language="sv").suggested_spelling, "var")
        self.assertEqual(self.index.analyze("qvinna", language="sv").suggested_spelling, "kvinna")

    def test_language_gate(self):
        self.assertEqual(self.index.analyze("baat", language="nb").suggested_spelling, "båt")
        self.assertIsNone(self.index.analyze("baat", language="sv").suggested_spelling)
        self.assertIsNone(self.index.analyze("baat").suggested_spelling)

    def test_unknown_names(self):
        for word in ("Aaron", "Aachen", "Aalto"):
            self.assertEqual(self.index.analyze(word, language="nb").candidates, ())

    def test_inflection_not_spelling(self):
        result = self.index.analyze("gingo", language="sv")
        self.assertEqual(result.candidates[0].target, "gick")
        self.assertIsNone(result.suggested_spelling)

    def test_exact_surface(self):
        word = "a\u0308fven"
        result = self.index.analyze(word, language="sv")
        self.assertEqual(result.suggested_spelling, "även")
        self.assertEqual(result.surface_bytes, word.encode("utf-8"))

    def test_ambiguity(self):
        index = HistoricalIndex([
            HistoricalEvidence("x", "a", "sv", "spelling", "authored"),
            HistoricalEvidence("x", "b", "sv", "spelling", "authored"),
        ])
        self.assertIsNone(index.analyze("x", language="sv").suggested_spelling)

    def test_invalid_relation(self):
        with self.assertRaises(ValueError):
            HistoricalIndex([HistoricalEvidence("x", "y", "sv", "unknown", "authored")])
