"""Independent WSD014 original receipt audit and corruption rejection."""

from copy import deepcopy
import json
import unittest

from experiments.swewic_char_context.audit import (
    SUMMARY, TRACES, _digest, audit,
)


class WSD014OriginalReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
        cls.traces = json.loads(TRACES.read_text(encoding="utf-8"))

    def test_exact_original_receipts_and_paired_evidence(self):
        outcome = audit(self.summary, self.traces)
        self.assertEqual(outcome["status"], "pass")
        self.assertEqual(outcome["test_full"], 1000)
        self.assertEqual(outcome["test_primary_clean"], 999)
        self.assertEqual(outcome["baseline_clean_correct"], 542)
        self.assertEqual(outcome["char_clean_correct"], 569)
        self.assertEqual(outcome["dev_selected"], "char_idf")
        self.assertTrue(outcome["dev_gate_eligible"])
        self.assertIn("not independently audited", outcome["warning"])

    def test_exact_char_paired_discordance_is_60_vs_33(self):
        observed = self.summary["paired"]["clean_test"]["char_idf"]
        self.assertEqual(observed["candidate_only_correct"], 60)
        self.assertEqual(observed["baseline_only_correct"], 33)
        self.assertEqual(observed["candidate_minus_baseline_correct"], 27)
        self.assertEqual(observed["paired_discordants"], 93)
        self.assertLess(observed["p_two_sided_exact"], .01)
        self.assertGreater(self.summary["dev_correct"]["char_idf"],
                           self.summary["dev_correct"]["word_idf"])

    def test_altered_original_prediction_fails_digest(self):
        traces = deepcopy(self.traces)
        row = traces["complete_test_trace"][10]
        row["decisions"]["char_idf"] = not row["decisions"]["char_idf"]
        with self.assertRaisesRegex(ValueError, "digest"):
            audit(self.summary, traces)

    def test_altered_score_without_prediction_changes_fails(self):
        summary = deepcopy(self.summary)
        summary["test_metrics"]["clean_test"]["char_idf"]["correct"] = 600
        with self.assertRaisesRegex(ValueError, "correct"):
            audit(summary, self.traces)

    def test_paired_numeric_receipt_corruption_fails(self):
        summary = deepcopy(self.summary)
        summary["paired"]["clean_test"]["char_idf"]["candidate_only_correct"] = 61
        with self.assertRaisesRegex(ValueError, "exact paired"):
            audit(summary, self.traces)

    def test_source_sha_or_source_code_drift_rejected(self):
        for key in ("model.py", "evaluate.py", "PROTOCOL_WSD014.md"):
            summary = deepcopy(self.summary)
            path = "experiments/swewic_char_context/" + key
            summary["code_sha256"][path] = "0" * 64
            with self.subTest(path=path):
                with self.assertRaisesRegex(ValueError, "source code"):
                    audit(summary, self.traces)

    def test_duplicate_missing_and_extra_cases_rejected(self):
        for mode in ("drop", "duplicate", "extra"):
            traces = deepcopy(self.traces)
            rows = traces["complete_dev_trace"]
            if mode == "drop":
                rows.pop()
            elif mode == "duplicate":
                rows[1] = deepcopy(rows[0])
            else:
                rows.append(dict(rows[0], case_id="dev:501"))
            with self.subTest(mode=mode):
                with self.assertRaises(ValueError):
                    audit(self.summary, traces)

    def test_source_labels_cannot_be_forged_even_with_new_digest(self):
        traces = deepcopy(self.traces)
        first = traces["complete_test_trace"][0]
        first["gold_same"] = not first["gold_same"]
        traces["complete_test_trace_sha256"] = _digest(traces["complete_test_trace"])
        summary = deepcopy(self.summary)
        summary["complete_test_trace_sha256"] = traces["complete_test_trace_sha256"]
        with self.assertRaisesRegex(ValueError, "distribution"):
            # Change one label; original source half/half check must fail.
            audit(summary, traces)

    def test_unapproved_model_selection_is_rejected(self):
        summary = deepcopy(self.summary)
        summary["operational_default"] = "blend_50_50"
        with self.assertRaisesRegex(ValueError, "selection"):
            audit(summary, self.traces)

    def test_private_text_and_external_source_are_absent(self):
        for row in (self.traces["complete_dev_trace"] +
                    self.traces["complete_test_trace"]):
            self.assertEqual(set(row), {"case_id", "gold_same", "decisions"})
            self.assertEqual(set(row["decisions"]),
                             {"word_idf", "char_idf", "blend_50_50"})
            self.assertTrue(all(type(v) is bool for v in row["decisions"].values()))
            self.assertFalse(any(key in row for key in
                                 ("sentence", "context", "focus", "source_text",
                                  "metadata", "private_question")))


if __name__ == "__main__":
    unittest.main()
