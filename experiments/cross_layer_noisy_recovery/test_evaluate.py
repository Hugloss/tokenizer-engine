import unittest
from .evaluate import evaluate

class EvaluateTests(unittest.TestCase):
    def test_annotation_invariance(self):
        rows = [{"id": "a", "text": "Vi lagar skor.", "label": "repair",
                 "mention": "skoreparation", "components": ["sko", "reparation"]}]
        seen = []
        def model(source, candidates):
            seen.append(source)
            with self.assertRaises(TypeError):
                candidates["new"] = "new"
            return "repair"
        labels = {"repair": "lagning", "sales": "handel"}
        first, a = evaluate(rows, labels, model)
        second, b = evaluate([dict(rows[0], label="sales", mention="skobutik")],
                             labels, model)
        self.assertEqual(a, b)
        self.assertEqual(seen[0], seen[1])
        self.assertEqual((first.correct_answerable, second.correct_answerable), (1, 0))

    def test_invalid_predictions(self):
        rows = [{"id": "a", "text": "text", "label": None}]
        for value in ("unknown", "", 123, []):
            with self.assertRaises(ValueError):
                evaluate(rows, {"a": "meaning"}, lambda s, c: value)

    def test_preflight_before_inference(self):
        row = {"id": "a", "text": "text", "label": None}
        def forbidden(*args):
            self.fail("model invoked before validation")
        for rows in ([row, row], [row, dict(row, id="b", text="")],
                     [dict(row, label="missing")]):
            with self.assertRaises(ValueError):
                evaluate(rows, {"a": "meaning"}, forbidden)
