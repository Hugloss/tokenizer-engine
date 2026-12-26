"""Authored D8 fixtures. Synthetic scores; no calibration claim."""
import unittest

from tokenizer_engine.contract import Score

from tokenizer_engine.abstention import (
    coverage_curve, decide, select_threshold)

# High scores mostly correct, low scores mostly wrong.
SCORED = [(0.9, True), (0.8, True), (0.7, True), (0.6, False),
          (0.5, True), (0.4, False), (0.3, False), (0.2, False)]


class AbstentionTests(unittest.TestCase):
    def test_direct_cutoffs_preserve_score_kind(self):
        score = Score(0.7, "log_weight")
        self.assertTrue(decide(score, Score(0.6, "log_weight")))
        with self.assertRaisesRegex(ValueError, "kind"):
            decide(score, Score(0.6, "heuristic_strength"))
        with self.assertRaisesRegex(ValueError, "kind"):
            decide(0.7, Score(0.6, "log_weight"))
        with self.assertRaises(ValueError):
            coverage_curve([(10**400, True)])

    def test_labelled_score_ties_and_application(self):
        score = Score(0.9, "log_weight")
        other = Score(0.9, "heuristic_strength")
        rows = [(score, True), (score, False)]
        point = select_threshold(rows, target_accuracy=0.5)
        self.assertEqual((point.covered, point.score_kind), (2, "log_weight"))
        self.assertTrue(decide(score, point))
        self.assertFalse(decide(score, select_threshold(rows, target_accuracy=1)))
        with self.assertRaises(ValueError):
            decide(other, point)
        with self.assertRaises(ValueError):
            coverage_curve(rows + [(other, True)])

    def test_rejects_non_validation_and_invalid_scores(self):
        with self.assertRaises(ValueError):
            select_threshold(SCORED, target_accuracy=0.9, split="test")
        for row in ((float("nan"), True), (float("inf"), False), (1, 2)):
            with self.assertRaises(ValueError):
                coverage_curve([row])

    def test_curve_endpoints(self):
        curve = coverage_curve(SCORED)
        self.assertEqual(curve[0].coverage, 0.125)
        self.assertEqual(curve[0].covered_accuracy, 1.0)
        self.assertEqual(curve[-1].coverage, 1.0)
        self.assertEqual(curve[-1].covered_accuracy, 0.5)

    def test_select_threshold_meets_target_at_max_coverage(self):
        point = select_threshold(SCORED, target_accuracy=0.75)
        self.assertIsNotNone(point)
        self.assertGreaterEqual(point.covered_accuracy, 0.75)
        # threshold 0.5: covered 5, correct 4 -> 0.8 accuracy
        self.assertEqual(point.threshold, 0.5)
        self.assertEqual(point.coverage, 0.625)

    def test_unreachable_target_returns_none(self):
        self.assertIsNone(select_threshold(
            [(0.9, False), (0.8, True)], target_accuracy=1.0))

    def test_decide_and_validation(self):
        self.assertTrue(decide(0.5, 0.5))
        self.assertFalse(decide(0.4, 0.5))
        with self.assertRaises(ValueError):
            coverage_curve([])
        with self.assertRaises(ValueError):
            select_threshold(SCORED, target_accuracy=1.5)


if __name__ == "__main__":
    unittest.main()
