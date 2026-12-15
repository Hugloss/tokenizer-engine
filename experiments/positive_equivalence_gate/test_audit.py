"""WSD017 original complete negative calibration/audit receipt verification."""

from copy import deepcopy
import json
import unittest

from experiments.positive_equivalence_gate.audit import SUMMARY, TRACES, audit


class PositiveEquivalenceReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.summary=json.loads(SUMMARY.read_text(encoding="utf-8"))
        cls.traces=json.loads(TRACES.read_text(encoding="utf-8"))

    def test_exact_published_original_without_publisher_test(self):
        report=audit(self.summary,self.traces)
        self.assertEqual(report["status"],"pass")
        self.assertEqual((report["calibration_n"],report["audit_n"]),(300,200))
        self.assertEqual(report["chosen_cutoff"],.15)
        self.assertEqual(report["publisher_test_cases_parsed"],0)
        self.assertFalse(report["audit_success_criterion_met"])

    def test_original_negative_audit_outcome_and_drop_in_coverage(self):
        a,b=self.summary["audit_metrics"]["WSD014_baseline"],self.summary["audit_metrics"]["positive_only_guard"]
        self.assertEqual((a["tp"],a["fp"]),(20,6))
        self.assertEqual((b["tp"],b["fp"]),(10,3))
        self.assertEqual((a["positive_selected"],b["positive_selected"]),(26,13))
        self.assertEqual(a["selected_precision"],b["selected_precision"])
        self.assertEqual(a["false_discovery_fraction"],b["false_discovery_fraction"])
        self.assertLess(b["positive_recall"],a["positive_recall"])

    def test_calibration_success_is_not_a_test_precision_claim(self):
        a=self.summary["calibration_metrics"]["WSD014_baseline"]
        b=self.summary["calibration_metrics"]["positive_only_guard"]
        self.assertEqual((a["tp"],a["fp"]),(30,9))
        self.assertEqual((b["tp"],b["fp"]),(14,2))
        self.assertGreater(b["selected_precision"],a["selected_precision"])
        self.assertFalse(self.summary["audit_success_criterion_met"])

    def test_trace_decision_corruption_rejected(self):
        modified=deepcopy(self.traces)
        row=modified["audit"]["positive_only_guard"][0]
        row["positive_decision"]=False
        with self.assertRaises(ValueError):
            audit(self.summary,modified)

    def test_numeric_metric_corruption_rejected(self):
        result=deepcopy(self.summary)
        result["audit_metrics"]["positive_only_guard"]["fp"]=0
        with self.assertRaises(ValueError):
            audit(result,self.traces)

    def test_wrong_trained_source_fingerprint_rejected(self):
        result=deepcopy(self.summary)
        result["original_WSD015_dev_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"source"):
            audit(result,self.traces)

    def test_missing_audit_arm_and_shortened_cohort_rejected(self):
        modified=deepcopy(self.traces)
        del modified["audit"]["WSD014_baseline"]
        with self.assertRaises(ValueError):
            audit(self.summary,modified)
        modified=deepcopy(self.traces)
        modified["audit"]["positive_only_guard"].pop()
        with self.assertRaises(ValueError):
            audit(self.summary,modified)

    def test_false_promotion_or_unapproved_cutoff_rejected(self):
        modified=deepcopy(self.summary)
        modified["not_production_released"]=False
        with self.assertRaises(ValueError):
            audit(modified,self.traces)
        modified=deepcopy(self.summary)
        modified["policy"]["chosen_cutoff"]=.05
        with self.assertRaises(ValueError):
            audit(modified,self.traces)

    def test_derived_source_and_outputs_contain_no_publisher_text(self):
        for section in ("calibration","audit"):
            for arm,records in self.traces[section].items():
                for row in records:
                    self.assertEqual(set(row),{
                        "case_id","dev_score","gold_same","positive_decision","arm"})
                    self.assertTrue(row["positive_decision"] is None or
                                    row["positive_decision"] is True)
                    self.assertNotIn("context",row)
                    self.assertNotIn("text",row)
                    self.assertNotIn("focus",row)


if __name__=="__main__":
    unittest.main()
