import unittest
from .metrics import score

class MetricsTests(unittest.TestCase):
    def setUp(self):
        self.rows = [{"id": "a", "label": "repair"},
                     {"id": "b", "label": None},
                     {"id": "c", "label": "sales"}]

    def test_perfect(self):
        m = score(self.rows, {"a": "repair", "b": None, "c": "sales"})
        self.assertEqual((m.correct_answerable, m.correct_abstention,
                          m.covered, m.selective_risk), (2, 1, 2, 0))

    def test_all_abstain(self):
        m = score(self.rows, dict.fromkeys("abc"))
        self.assertEqual((m.correct_answerable, m.correct_abstention,
                          m.covered, m.selective_risk), (0, 1, 0, None))

    def test_wrong_covered(self):
        m = score(self.rows, {"a": "sales", "b": "repair", "c": None})
        self.assertEqual((m.wrong_covered, m.selective_risk), (2, 1))

    def test_missing_extra_duplicate(self):
        for predictions in ({"a": None}, dict.fromkeys("abcd")):
            with self.assertRaises(ValueError):
                score(self.rows, predictions)
        with self.assertRaises(ValueError):
            score(self.rows + self.rows, dict.fromkeys("abc"))

    def test_invalid_label(self):
        with self.assertRaises(ValueError):
            score(self.rows, {"a": "", "b": None, "c": "sales"})
