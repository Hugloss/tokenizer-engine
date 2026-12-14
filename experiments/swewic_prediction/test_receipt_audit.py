"""Tamper-detect frozen real Swedish predictions, not just headline scores."""

from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from experiments.swewic_prediction.audit_receipt import (
    RECEIPT, audit_data, audit_receipt,
)


class WSD006ReceiptAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=json.loads(RECEIPT.read_text(encoding="utf-8"))

    def test_exact_frozen_receipt_and_source_codes(self):
        self.assertTrue(audit_receipt())

    def test_single_prediction_tamper_fails_pin_even_without_stat_change(self):
        changed=deepcopy(self.original)
        changed["original"]["test_trace"][4]["probability"] += 0.0000001
        with TemporaryDirectory() as d:
            path=Path(d)/"bad.json"
            path.write_text(json.dumps(changed,indent=2)+"\n",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"receipt byte identity"):
                audit_receipt(path)

    def test_case_id_missing_or_gold_label_fabricated_fails(self):
        for key,value in (("case_id","test:9999"),("gold_same",None)):
            changed=deepcopy(self.original)
            changed["original"]["test_trace"][40][key]=value
            with self.assertRaises(ValueError):
                audit_data(changed,check_source=False)

    def test_cannot_fabricate_selective_risk_success(self):
        changed=deepcopy(self.original)
        changed["original"]["test_trace"][2]["decisions"]["logistic_selective"]=True
        with self.assertRaisesRegex(ValueError,"selective baseline"):
            audit_data(changed,check_source=False)

    def test_changed_summary_accuracy_or_coverage_is_rejected(self):
        for key,value in (("correct",999),("selected",0)):
            changed=deepcopy(self.original)
            changed["original"]["test_views"]["clean_test"]["window_cosine"][key]=value
            with self.assertRaises(ValueError):
                audit_data(changed,check_source=False)

    def test_source_or_model_parameter_tamper_fails(self):
        changed=deepcopy(self.original)
        changed["original"]["fit"]["model_weights"][0]+=0.01
        with self.assertRaisesRegex(ValueError,"fit/source"):
            audit_data(changed,check_source=False)
        changed=deepcopy(self.original)
        changed["code_blob_sha"]["baseline"]="0"*40
        with self.assertRaisesRegex(ValueError,"source identity"):
            audit_data(changed)

    def test_paired_model_claim_must_match_raw_predictions(self):
        changed=deepcopy(self.original)
        changed["paired_exact_exploratory"]["cosine_vs_logistic"][
            "a_correct_b_wrong"] += 1
        with self.assertRaisesRegex(ValueError,"paired benchmark mismatch"):
            audit_data(changed,check_source=False)


if __name__=="__main__":
    unittest.main()
