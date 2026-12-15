"""WSD017 authored synthetic numeric controls and WSD015 DEV-only source pin."""

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from experiments.positive_equivalence_gate import evaluate as experiment


class PositiveEquivalenceStudyTests(unittest.TestCase):
    def test_exact_frozen_dev_source_without_original_test(self):
        rows = experiment.read_original_dev()
        self.assertEqual(len(rows), 500)
        self.assertEqual(sum(r["gold_same"] for r in rows), 250)
        self.assertEqual(experiment._digest(rows), experiment.ORIGINAL_DEV_SHA256)
        self.assertTrue(all(set(r) == {"case_id", "gold_same", "decisions", "dev_score"}
                            for r in rows))
        original_text = experiment.SOURCE.read_text(encoding="utf-8")
        self.assertNotIn('"test":', original_text)
        self.assertNotIn('"sentence":', original_text)
        self.assertNotIn('"context":', original_text)
        self.assertNotIn('"focus":', original_text)
        self.assertNotIn('"private_question":', original_text)
        self.assertGreater(original_text.count('"dev_score":'), 400)

    def test_fixed_source_ID_only_partition_sizes_and_class_support(self):
        rows = experiment.read_original_dev()
        first, second = experiment.partition(rows)
        self.assertEqual((len(first), len(second)), (300, 200))
        ids1 = {x["case_id"] for x in first}
        ids2 = {x["case_id"] for x in second}
        self.assertEqual(len(ids1 & ids2), 0)
        self.assertEqual(len(ids1 | ids2), 500)
        self.assertTrue(75 <= sum(x["gold_same"] for x in first) <= 225)
        self.assertTrue(75 <= sum(x["gold_same"] for x in second) <= 125)

    def test_partition_ignores_gold_scores_and_original_order(self):
        rows = experiment.read_original_dev()
        left, right = experiment.partition(rows)
        changed = tuple({
            **row, "gold_same": not row["gold_same"],
            "dev_score": 1.0-row["dev_score"]
        } for row in reversed(rows))
        a, b = experiment.partition(changed)
        self.assertEqual({x["case_id"] for x in a},
                         {x["case_id"] for x in left})
        self.assertEqual({x["case_id"] for x in b},
                         {x["case_id"] for x in right})

    def test_positive_only_metrics_include_abstained_gold_negative(self):
        rows = (
            {"case_id": "x", "dev_score": .2, "gold_same": True},
            {"case_id": "y", "dev_score": .1, "gold_same": True},
            {"case_id": "z", "dev_score": .15, "gold_same": False},
            {"case_id": "q", "dev_score": .03, "gold_same": False},
        )
        result = experiment.counts(rows, .12)
        self.assertEqual((result["positive_selected"], result["abstained"]), (2, 2))
        self.assertEqual((result["tp"], result["fp"]), (1, 1))
        self.assertEqual(result["positive_recall"], .5)
        self.assertEqual(result["selected_precision"], .5)
        self.assertEqual(result["false_discovery_fraction"], .5)
        none = experiment.counts(rows, None)
        self.assertEqual(none["positive_selected"], 0)
        self.assertEqual(none["abstained"], 4)
        self.assertIsNone(none["selected_precision"])
        self.assertEqual(none["overall_positive_selection_rate"], 0)

    def test_exact_original_source_digest_rejects_relabel_and_scores(self):
        source = json.loads(experiment.SOURCE.read_text(encoding="utf-8"))
        for key, value in (("gold_same", False), ("dev_score", .999)):
            corrupted = deepcopy(source)
            first = corrupted["dev"][0]
            first[key] = (not first[key]) if key == "gold_same" else value
            with tempfile.TemporaryDirectory() as work:
                name = Path(work) / "edited_dev.json"
                name.write_text(json.dumps(corrupted, ensure_ascii=False), encoding="utf-8")
                with patch.object(experiment, "SOURCE", name):
                    with self.assertRaisesRegex(ValueError, "digest"):
                        experiment.read_original_dev()

    def test_missing_or_duplicate_source_identity_fails(self):
        source = json.loads(experiment.SOURCE.read_text(encoding="utf-8"))
        copies = deepcopy(source)
        copies["dev"][1]["case_id"] = copies["dev"][0]["case_id"]
        with tempfile.TemporaryDirectory() as work:
            name = Path(work) / "dupe.json"
            name.write_text(json.dumps(copies, ensure_ascii=False), encoding="utf-8")
            with patch.object(experiment, "SOURCE", name):
                with self.assertRaises(ValueError):
                    experiment.read_original_dev()

    def test_wrong_expected_source_or_missing_balance_fails(self):
        rows = experiment.read_original_dev()
        with self.assertRaises(ValueError):
            experiment.partition(rows[:-1])
        malformed = tuple({
            **row, "gold_same": True
        } for row in rows)
        with self.assertRaisesRegex(ValueError, "lacks both classes"):
            experiment.partition(malformed)

    def test_frozen_policy_grid_and_provenance_constant(self):
        self.assertEqual(experiment.GRID,
                         (.05, .06, .07, .08, .09, .10, .12, .15, .20, .25))
        self.assertEqual(experiment.MIN_SELECTED, 12)
        self.assertEqual(experiment.MIN_POSITIVE_SUPPORT, 5)
        self.assertEqual(experiment.MAX_FALSE_DISCOVERY, .15)
        self.assertEqual(experiment.CALIBRATION_COUNT, 300)
        self.assertEqual(experiment.AUDIT_COUNT, 200)
        self.assertEqual(experiment.SALT, "WSD017-calibration-v1|")
        self.assertEqual(experiment.SUCCESS_AUDIT_MIN_PRECISION_GAIN, .10)


if __name__ == "__main__":
    unittest.main()
