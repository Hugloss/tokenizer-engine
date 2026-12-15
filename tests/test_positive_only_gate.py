"""Positive-only meaning-equivalence evidence must abstain safely."""

from dataclasses import FrozenInstanceError
import math
import unittest

from tokenizer_engine.positive_only_gate import (
    choose_positive_only_cutoff, positive_only_decision,
)


GOLD_SOURCE = "b" * 64
ROWS = (
    (.20, True), (.18, True), (.15, True), (.11, True), (.06, True),
    (.13, False), (.10, False), (.08, False), (.04, False), (.03, False),
)
GRID = (.05, .09, .11, .14, .18)


def qualify(rows=ROWS, **overrides):
    options = dict(
        scope="calibration", source_sha256=GOLD_SOURCE,
        cutoffs=GRID, min_selected=2,
        max_false_discovery_fraction=0.0,
        min_positive_support=2,
    )
    options.update(overrides)
    return choose_positive_only_cutoff(rows, **options)


class PositiveGateTests(unittest.TestCase):
    def test_selects_precision_safe_positive_cutoff(self):
        result = qualify()
        self.assertEqual(result.cutoff, .14)
        self.assertEqual(result.reason, "selected_calibration_policy")
        self.assertEqual(result.selected.tp, 3)
        self.assertEqual(result.selected.fp, 0)
        self.assertEqual(result.selected.positive_total, 5)
        self.assertEqual(result.selected.negative_total, 5)
        self.assertEqual(result.selected.selected, 3)
        self.assertEqual(result.selected.abstained, 7)
        self.assertEqual(result.selected.precision, 1)
        self.assertEqual(result.selected.false_discovery_fraction, 0)
        self.assertEqual(result.selected.positive_coverage, .6)
        self.assertEqual(len(result.candidate_curve), len(GRID))

    def test_no_admissible_cutoff_is_abstain_all_not_forced_same(self):
        result = qualify(min_selected=6, max_false_discovery_fraction=0)
        self.assertIsNone(result.cutoff)
        self.assertIsNone(result.selected)
        self.assertEqual(result.reason, "no_qualified_positive_cutoff")
        self.assertIsNone(positive_only_decision(.9, result.cutoff))

    def test_only_true_or_none_never_false(self):
        self.assertTrue(positive_only_decision(.16, .14))
        self.assertIsNone(positive_only_decision(.13, .14))
        self.assertIsNone(positive_only_decision(.2, None))
        self.assertTrue(positive_only_decision(.14, .14))
        for value in (True, "0.5", float("nan"), -1, 1.5):
            with self.assertRaises(ValueError):
                positive_only_decision(value, .14)
        for invalid in (False, 1.1, -.2, float("inf")):
            with self.assertRaises(ValueError):
                positive_only_decision(.5, invalid)

    def test_input_consumed_exactly_once_and_identity_reproducible(self):
        calls = []
        def values():
            for record in ROWS:
                calls.append(record)
                yield record
        first, second = qualify(values()), qualify(ROWS)
        self.assertEqual(calls, list(ROWS))
        self.assertEqual(first, second)
        self.assertEqual(len(first.observations_sha256), 64)

    def test_immutable_candidate_and_public_curve(self):
        report = qualify()
        with self.assertRaises((FrozenInstanceError, AttributeError)):
            report.selected = None
        with self.assertRaises((FrozenInstanceError, AttributeError)):
            report.candidate_curve[0].tp = 999

    def test_wrong_scope_and_source_identity_hard_error(self):
        for scope in ("test", "audit", "dev", "holdout", "", None):
            with self.subTest(scope=scope):
                with self.assertRaisesRegex(ValueError, "calibration-scope"):
                    qualify(scope=scope)
        for source in ("", "NO_SHA", "A"*64, None):
            with self.assertRaisesRegex(ValueError, "SHA256"):
                qualify(source_sha256=source)

    def test_reject_duplicate_unsorted_nonfinite_cutoff_grid(self):
        for grid in ((), (.14, .11), (.05, .05), (.02, True),
                     (.01, float("inf")), (.0, 1.2), (-.1, .1),
                     tuple([.05]*102)):
            with self.subTest(grid=grid):
                with self.assertRaises(ValueError):
                    qualify(cutoffs=grid)

    def test_invalid_fdr_support_and_empty_gold_class_rejected(self):
        for params in (
            {"min_selected": 0}, {"min_selected": True},
            {"min_positive_support": -1},
            {"max_false_discovery_fraction": float("nan")},
            {"max_false_discovery_fraction": 1.01},
            {"max_rows": 2},
        ):
            with self.subTest(params=params):
                with self.assertRaises(ValueError):
                    qualify(**params)
        for rows in ((), ((.1, True),), ((.1, False),)):
            with self.assertRaises(ValueError):
                qualify(rows)

    def test_invalid_scores_and_nonboolean_gold_rejected(self):
        for rows in (
            ((True, True), (.1, False)),
            ((float("nan"), True), (.1, False)),
            ((-1.0, True), (.1, False)),
            (("score", True), (.1, False)),
            ((.5, 1), (.1, False)),
            ((.5, None), (.1, False)),
        ):
            with self.subTest(rows=rows):
                with self.assertRaises(ValueError):
                    qualify(rows)


if __name__ == "__main__":
    unittest.main()
