"""Independent WSD015 real-source numeric receipt/corruption regression tests."""

from copy import deepcopy
import json
import unittest

from experiments.swewic_recall_guard.audit import NUMERIC, CASES, audit


class WSD015ReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.summary = json.loads(NUMERIC.read_text(encoding="utf-8"))
        cls.traces = json.loads(CASES.read_text(encoding="utf-8"))

    def test_exact_original_source_and_all_decisions_audited(self):
        outcome = audit(self.summary, self.traces)
        self.assertEqual(outcome["status"], "pass")
        self.assertEqual(outcome["dev"], 500)
        self.assertEqual(outcome["test_full"], 1000)
        self.assertEqual(outcome["test_primary_clean"], 999)
        self.assertEqual(outcome["baseline_clean_correct"], 569)
        self.assertEqual(outcome["guarded_clean_correct"], 565)
        self.assertEqual(outcome["selected_cutoff"], .03)
        self.assertTrue(outcome["guard_admitted_on_DEV"])
        self.assertTrue(outcome["test_guard_below_80_percent"])

    def test_preserve_negative_tradeoff_and_paired_counts(self):
        metrics = self.summary["test_metrics"]["clean_test"]
        a, b = metrics["baseline"], metrics["guarded"]
        self.assertEqual((a["tp"], a["tn"], a["fp"], a["fn"]),
                         (109, 460, 39, 391))
        self.assertEqual((b["tp"], b["tn"], b["fp"], b["fn"]),
                         (167, 398, 101, 333))
        paired = self.summary["paired"]["clean_test"]
        self.assertEqual(paired["guarded_only_correct"], 58)
        self.assertEqual(paired["baseline_only_correct"], 62)
        self.assertEqual(paired["guarded_minus_baseline_correct"], -4)
        self.assertGreater(paired["two_sided_exact_p"], .05)
        self.assertFalse(self.summary["model_promoted_to_default"])

    def test_dev_only_threshold_reconstructs_frozen_original(self):
        report = audit(self.summary, self.traces)
        self.assertTrue(report["guard_admitted_on_DEV"])
        policy = self.summary["policy"]
        self.assertEqual(policy["baseline_cutoff"], .05)
        self.assertEqual(policy["selected_cutoff"], .03)
        self.assertEqual(len(policy["dev_threshold_sweep"]), 21)
        self.assertEqual(self.summary["dev_metrics"]["baseline"]["correct"], 285)
        self.assertEqual(self.summary["dev_metrics"]["guarded"]["correct"], 286)
        self.assertEqual(self.summary["dev_metrics"]["guarded"]["tp"], 79)
        self.assertEqual(self.summary["dev_metrics"]["guarded"]["tn"], 207)

    def test_altered_original_prediction_fails_digest(self):
        traces = deepcopy(self.traces)
        row = traces["test"][12]
        row["decisions"]["guarded"] = not row["decisions"]["guarded"]
        with self.assertRaisesRegex(ValueError, "trace digest"):
            audit(self.summary, traces)

    def test_altered_development_score_fails_digest(self):
        traces = deepcopy(self.traces)
        traces["dev"][7]["dev_score"] += .001
        with self.assertRaisesRegex(ValueError, "trace digest"):
            audit(self.summary, traces)

    def test_dropped_or_duplicated_original_rows_fail(self):
        for key in ("test", "dev"):
            with self.subTest(split=key):
                traces = deepcopy(self.traces)
                traces[key].pop()
                with self.assertRaises(ValueError):
                    audit(self.summary, traces)
                traces = deepcopy(self.traces)
                traces[key][1]["case_id"] = traces[key][0]["case_id"]
                with self.assertRaises(ValueError):
                    audit(self.summary, traces)

    def test_guard_promotion_or_threshold_tampering_rejected(self):
        for key, value in (("model_promoted_to_default", True), ("original_run_id", 1)):
            with self.subTest(key=key):
                summary = deepcopy(self.summary)
                summary[key] = value
                with self.assertRaises(ValueError):
                    audit(summary, self.traces)
        summary = deepcopy(self.summary)
        summary["policy"]["selected_cutoff"] = .01
        with self.assertRaisesRegex(ValueError, "selection"):
            audit(summary, self.traces)

    def test_inflated_confusion_or_paired_result_fails(self):
        summary = deepcopy(self.summary)
        summary["test_metrics"]["clean_test"]["guarded"]["correct"] = 999
        with self.assertRaisesRegex(ValueError, "metric"):
            audit(summary, self.traces)
        summary = deepcopy(self.summary)
        summary["paired"]["clean_test"]["guarded_only_correct"] = 200
        with self.assertRaisesRegex(ValueError, "paired"):
            audit(summary, self.traces)

    def test_corrupted_source_code_or_source_manifest_rejected(self):
        path = "src/tokenizer_engine/recall_guard.py"
        summary = deepcopy(self.summary)
        summary["source_code_sha256"][path] = "0"*64
        with self.assertRaisesRegex(ValueError, "code or protocol"):
            audit(summary, self.traces)
        summary = deepcopy(self.summary)
        summary["source_zip_sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError, "publisher source"):
            audit(summary, self.traces)

    def test_forged_gold_even_with_modified_receipt_headers_rejected(self):
        traces = deepcopy(self.traces)
        traces["test"][0]["gold_same"] = not traces["test"][0]["gold_same"]
        with self.assertRaises(ValueError):
            audit(self.summary, traces)

    def test_publisher_text_and_private_content_not_embedded_in_archive(self):
        self.assertEqual(len(self.traces["dev"]), 500)
        self.assertEqual(len(self.traces["test"]), 1000)
        for split, expected in (("dev", {"case_id","gold_same","decisions","dev_score"}),
                                ("test", {"case_id","gold_same","decisions"})):
            for row in self.traces[split]:
                self.assertEqual(set(row), expected)
                self.assertEqual(set(row["decisions"]), {"baseline","guarded"})
                self.assertTrue(all(type(x) is bool for x in row["decisions"].values()))
                self.assertNotIn("context", row)
                self.assertNotIn("sentence", row)
                self.assertNotIn("focus", row)
                self.assertNotIn("publisher_meta", row)


if __name__ == "__main__":
    unittest.main()
