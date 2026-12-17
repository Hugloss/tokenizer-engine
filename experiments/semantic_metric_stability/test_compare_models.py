import unittest
import math
from benchmark import rows
from compare_models import run

class ReceiptTests(unittest.TestCase):
    def test_receipt(self):
        result = run()
        self.assertEqual(set(result), {"character","lexical","combined","hard","soft","dropout"})
        for arm, splits in result.items():
            self.assertEqual(set(splits), {"train","dev","test"})
            for split, receipt in splits.items():
                expected = list(rows(split))
                actual = receipt["rows"]
                self.assertEqual(len(actual),len(expected))
                for row, (family,pair,label,kind) in zip(actual,expected):
                    self.assertEqual((row["family"],row["pair"],row["label"],row["kind"]),(family,pair,label,kind))
                    self.assertTrue(math.isfinite(row["probability"]))
                    self.assertTrue(0 <= row["probability"] <= 1)
                self.assertEqual(receipt["total"],len(expected))
                self.assertEqual(receipt["correct"],sum((r["probability"]>=.5)==r["label"] for r in actual))
                self.assertAlmostEqual(receipt["brier"],math.fsum((r["probability"]-r["label"])**2 for r in actual)/len(actual),places=14)
                for kind in ("identity","variant"):
                    subset = [r for r in actual if r["kind"]==kind]
                    self.assertEqual(receipt["by_kind"][kind],{"total":len(subset),"correct":sum((r["probability"]>=.5)==r["label"] for r in subset)})
