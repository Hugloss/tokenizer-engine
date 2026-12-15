"""SEM002 — independent source/whole-receipt and corruption controls."""
import copy
import json
from pathlib import Path
import unittest

from audit import audit_data, audit_file, FIXED_GOLD_SHA256, RECEIPT_SHA256


ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/"benchmarks/semantic_counterbalance"


class AuditedPublicCounterbalance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw={
            seed:json.loads(
                (SOURCE/f"receipt_SEM002_seed{seed}.json").read_text(
                    encoding="utf-8"))
            for seed in ("0","123")
        }

    def reject(self,fn,*,seed="0",strict=False):
        data=copy.deepcopy(self.raw[seed])
        fn(data)
        with self.assertRaisesRegex(ValueError,"SEM002 evidence"):
            audit_data(data,seed=seed,strict_original=strict,
                       source_check=False,independently_recompute=True)

    def test_exact_complete_original_seed0_and_seed123_receipts(self):
        for seed in ("0","123"):
            with self.subTest(seed=seed):
                verified=audit_file(seed=seed,source_check=True)
                self.assertEqual(verified,{
                    "original_receipt_seed":seed,
                    "public_cases":36,"controls":5,
                    "source_checked":True,
                    "independently_recomputed":True,
                    "original_sha_checked":True,
                    "external_model_predictions_tested":False,
                })

    def test_all_original_controls_have_identical_result_across_seeds(self):
        a,b=self.raw["0"],self.raw["123"]
        self.assertEqual({k:v for k,v in a.items() if k!="seed"},
                         {k:v for k,v in b.items() if k!="seed"})
        self.assertNotEqual(RECEIPT_SHA256["0"],RECEIPT_SHA256["123"])

    def test_swap_input_sha_forgery_rejected(self):
        self.reject(lambda x:x.update(swapped_inputs_sha256="0"*64))

    def test_changed_original_source_identity_rejected(self):
        self.reject(lambda x:x["source"].update(original_cases="0"*64))

    def test_fake_external_model_measurement_rejected(self):
        self.reject(lambda x:x.update(external_model_predictions_tested=True))

    def test_overclaimed_accuracy_not_accepted(self):
        self.reject(lambda x:x["controls"]["always_a_both"].update(
            both_correct=15))

    def test_overclaimed_position_consistency_not_accepted(self):
        self.reject(lambda x:x["controls"]["always_a_both"].update(
            semantic_consistent=36))

    def test_underreported_abstention_negative_control_not_accepted(self):
        self.reject(lambda x:x["controls"]["abstain_all_both"].update(
            both_correct=36))

    def test_dropped_phenomenon_fail_closed(self):
        self.reject(lambda x:x["controls"]["always_a_both"][
            "per_phenomenon"].pop("literal_figurative"))

    def test_forged_hashseed_or_measured_commit_rejected(self):
        self.reject(lambda x:x.update(seed="123"))
        self.reject(lambda x:x.update(source_commit="0"*40))

    def test_dropped_controls_and_denominator_forgery_rejected(self):
        self.reject(lambda x:x["controls"].pop("always_b_both"))
        self.reject(lambda x:x.update(cases=35))

    def test_original_shas_detect_recomputed_but_changed_summary(self):
        self.reject(lambda x:x["controls"]["always_a_both"].update(
            same_raw_position_selected=34),strict=True)

    def test_source_pins_include_original_unchanged_sem001(self):
        self.assertEqual(self.raw["0"]["source"]["original_cases"],
                         FIXED_GOLD_SHA256)
        self.assertEqual(
            self.raw["0"]["original_inputs_sha256"],
            self.raw["123"]["original_inputs_sha256"])

    def test_wrong_seed_receipt_crossload_rejected(self):
        with self.assertRaisesRegex(ValueError,"SEM002 evidence"):
            audit_data(self.raw["0"],seed="123",strict_original=True)


if __name__=="__main__":
    unittest.main()
