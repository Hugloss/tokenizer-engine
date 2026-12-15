"""DEV-only recall policy numerical oracles and rejection controls."""

from dataclasses import FrozenInstanceError, replace
import hashlib
import json
import random
import unittest

from tokenizer_engine.recall_guard import choose_guarded_recall


DIGEST = "a" * 64
GRID = (.02, .025, .03, .04, .05)
LABELS = (
    (.09, True), (.07, True), (.06, True), (.03, True), (.02, True),
    (.01, False), (.02, False), (.025, False), (.035, False), (.04, False),
)


def sweep(rows=LABELS, **kwargs):
    config = dict(
        scope="dev", source_sha256=DIGEST,
        thresholds=GRID, baseline_cutoff=.05,
        min_negative_correct=3, max_correct_loss=1,
        min_true_positive_gain=1,
    )
    config.update(kwargs)
    return choose_guarded_recall(rows, **config)


class GuardedRecallTests(unittest.TestCase):
    def test_select_gain_while_retaining_specificity_and_total_accuracy(self):
        chosen = sweep()
        self.assertTrue(chosen.admitted)
        self.assertEqual(chosen.reason, "recall_qualified")
        self.assertEqual(chosen.cutoff, .03)
        self.assertEqual(len(chosen.sweep), 5)
        self.assertEqual((chosen.baseline.tp, chosen.baseline.tn,
                          chosen.baseline.fp, chosen.baseline.fn), (3, 5, 0, 2))
        self.assertEqual((chosen.selected.tp, chosen.selected.tn,
                          chosen.selected.fp, chosen.selected.fn), (4, 3, 2, 1))
        self.assertEqual(chosen.selected.accuracy, .7)
        self.assertEqual(chosen.selected.recall, .8)
        self.assertEqual(chosen.selected.specificity, .6)
        self.assertEqual(chosen.selected.precision, 4 / 6)
        self.assertEqual(chosen.observed, 10)
        self.assertEqual(chosen.scope, "dev")
        self.assertEqual(len(chosen.observations_sha256), 64)

    def test_negative_no_admissible_gain_preserves_baseline(self):
        chosen = sweep(min_negative_correct=5)
        self.assertFalse(chosen.admitted)
        self.assertEqual(chosen.cutoff, .05)
        self.assertEqual(chosen.selected, chosen.baseline)
        self.assertEqual(chosen.reason, "no_qualified_dev_cutoff")

    def test_one_pass_source_input_is_consumed_once(self):
        consumed = []
        def stream():
            for record in LABELS:
                consumed.append(record)
                yield record
        report = sweep(stream())
        self.assertEqual(consumed, list(LABELS))
        self.assertEqual(report.observed, len(LABELS))

    def test_order_changes_identity_but_not_aggregate_confusions(self):
        shuffled = list(LABELS)
        random.Random(551).shuffle(shuffled)
        a, b = sweep(), sweep(shuffled)
        self.assertEqual(a.sweep, b.sweep)
        self.assertEqual(a.selected, b.selected)
        self.assertNotEqual(a.observations_sha256, b.observations_sha256)

    def test_threshold_guard_must_reject_test_scope(self):
        for scope in ("test", "train", "holdout", "", "validation", None):
            with self.subTest(scope=scope):
                with self.assertRaisesRegex(ValueError, "DEV scope"):
                    sweep(scope=scope)

    def test_thresholds_need_strict_numeric_ascending_unique_reference(self):
        for grid in ((), (.05, .04), (.03, .03, .05), (.02, .03),
                     (True, .05), (float("nan"), .05), (-.1, .05),
                     (.05, 1.01), (.01,)*102):
            with self.subTest(grid=grid):
                with self.assertRaises(ValueError):
                    sweep(thresholds=grid)
        for baseline in (.0, .051, float("inf"), True):
            with self.subTest(baseline=baseline):
                with self.assertRaises(ValueError):
                    sweep(baseline_cutoff=baseline)

    def test_bogus_scores_labels_digest_and_empty_class_fail_closed(self):
        for wrong in (
            [(True, True)], [(float("nan"), True)],
            [(-1., False)], [(1.01, False)],
            [(.5, 1)], [(.5, None)], [(.5, "yes")],
            [("a", False)], [(float("inf"), False)],
        ):
            with self.subTest(wrong=wrong):
                with self.assertRaises(ValueError):
                    sweep(wrong)
        for rows in ((), ((.1, True),), ((.2, False),)):
            with self.assertRaises(ValueError):
                sweep(rows)
        with self.assertRaises(ValueError):
            sweep(source_sha256="an unverified label")
        with self.assertRaises(ValueError):
            sweep(max_rows=4)

    def test_invalid_budget_values_cannot_weaken_policy_silently(self):
        for args in (
            {"min_negative_correct": -1},
            {"min_negative_correct": True},
            {"max_correct_loss": -1},
            {"max_correct_loss": .25},
            {"min_true_positive_gain": 0},
            {"min_true_positive_gain": True},
            {"min_negative_correct": 6},
        ):
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    sweep(**args)

    def test_snapshot_is_immutable_and_deterministic(self):
        first, second = sweep(), sweep()
        self.assertEqual(first, second)
        with self.assertRaises((FrozenInstanceError, AttributeError)):
            first.selected = first.baseline
        with self.assertRaises((FrozenInstanceError, AttributeError)):
            first.sweep[0].tp = 999
        self.assertEqual(first.sweep[0].tp, second.sweep[0].tp)


if __name__ == "__main__":
    unittest.main()
