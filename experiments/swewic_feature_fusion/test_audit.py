"""WSD016 original DEV-only source/metrics/mutation independent audit."""
import copy
import json
from pathlib import Path
import unittest

from audit import audit_file,audit_data,ORIGINAL_SHA256


ROOT=Path(__file__).resolve().parents[2]
ORIGINAL=ROOT/"experiments/swewic_feature_fusion/receipt_WSD016.json"


class NegativeDevelopmentResultAudits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=json.loads(ORIGINAL.read_text(encoding="utf-8"))

    def reject(self,fn,*,strict=False):
        data=copy.deepcopy(self.original)
        fn(data)
        with self.assertRaisesRegex(ValueError,"WSD016 evidence"):
            audit_data(data,strict_original=strict,source_check=False)

    def test_exact_original_source_and_all_500_scores_audited(self):
        report=audit_file(source_check=True)
        self.assertEqual(report["DEV_rows"],500)
        self.assertEqual(report["all_11_thresholds"],11)
        self.assertTrue(report["passed_original_git_blobs"])
        self.assertFalse(report["gate_passed"])
        self.assertFalse(report["model_promoted"])

    def test_original_negative_gate_cannot_be_promoted(self):
        self.reject(lambda x:x.update(audit_gate_all_passed=True))

    def test_original_audit_confusion_cannot_be_forged(self):
        self.reject(lambda x:x["audit"]["metrics"]["fused_logit"].update(tp=100))

    def test_original_char_control_cannot_be_dropped(self):
        self.reject(lambda x:x["audit"]["metrics"].pop("char_cosine_fixed_005"))

    def test_original_model_accuracy_claim_cannot_be_replaced(self):
        self.reject(lambda x:x.update(model_promoted=True))

    def test_test_data_must_never_be_claimed_parsed(self):
        self.reject(lambda x:x.update(test_jsonl_member_read=True))
        self.reject(lambda x:x.update(real_original_test_executed=True))

    def test_trained_model_source_cannot_be_replaced(self):
        self.reject(lambda x:x.update(fusion_train_fit_sha256_without_weights="0"*64),
                    strict=True)

    def test_calibration_threshold_cannot_be_tuned_after_audit(self):
        self.reject(lambda x:x.update(selected_fused_threshold=.5))
        self.reject(lambda x:x["calibration_grid"].pop())

    def test_one_original_pair_probability_cannot_change(self):
        self.reject(lambda x:x["dev_case_trace"][4].update(
            fusion_probability=.99))

    def test_case_id_order_and_partition_must_be_source_derived(self):
        self.reject(lambda x:x["dev_case_trace"][0].update(case_id="dev:999"))
        self.reject(lambda x:x["dev_case_trace"][0].update(cohort="forged"))

    def test_original_dev_label_cannot_change(self):
        self.reject(lambda x:x["dev_case_trace"][10].update(
            gold_same=not x["dev_case_trace"][10]["gold_same"]))

    def test_source_pinned_input_sha_cannot_be_forged(self):
        self.reject(lambda x:x["source_sha256"].update(
            **{"experiments/swewic_feature_fusion/model.py":"0"*64}))

    def test_no_publisher_text_fields_are_accepted(self):
        self.reject(lambda x:x["dev_case_trace"][0].update(
            original_sentence="publisher content not authorized"))

    def test_original_source_sizes_are_frozen(self):
        self.reject(lambda x:x.update(development_cases=499))
        self.reject(lambda x:x.update(train_cases=0))

    def test_original_sha_detects_even_rehashed_row_mutations(self):
        self.reject(lambda x:x["audit_admission_gates"].update(
            same_recall_at_least_040=False),strict=True)


if __name__=="__main__":
    unittest.main()
