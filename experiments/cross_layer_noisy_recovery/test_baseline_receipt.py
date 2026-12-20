import json
from pathlib import Path
import unittest

from .baselines import predict
from .evaluate import evaluate

ROOT = Path(__file__).parent

class BaselineReceiptTests(unittest.TestCase):
    def test_native_parity(self):
        rows = json.loads((ROOT / "pilot.json").read_text(encoding="utf-8"))["rows"]
        labels = json.loads((ROOT / "candidates.json").read_text(encoding="utf-8"))["labels"]
        receipt = json.loads((ROOT / "baseline_receipt.json").read_text(encoding="utf-8"))
        self.assertEqual(len(receipt["rows"]), len(rows))
        for row, archived in zip(rows, receipt["rows"]):
            self.assertEqual((row["id"], row["split"], row["label"]),
                             (archived["id"], archived["split"], archived["gold"]))
        for method in ("abstain", "word", "trigram"):
            result, predictions = evaluate(rows, labels,
                lambda source, candidates: predict(source.text, candidates, method))
            expected = {row["id"]: row["predictions"][method] for row in receipt["rows"]}
            self.assertEqual(predictions, expected)
            self.assertEqual(result.correct_answerable + result.correct_abstention,
                             receipt["totals"][method])

    def test_ties_and_no_overlap(self):
        for method in ("word", "trigram"):
            self.assertIsNone(predict("abc", {"a": "abc", "b": "abc"}, method))
            self.assertIsNone(predict("abc", {"a": "xyz"}, method))
