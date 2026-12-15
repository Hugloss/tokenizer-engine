"""WSD019 complete original no-source membership/accuracy audit tests."""
import copy
import json
from pathlib import Path
import unittest

from audit import audit_file, independent_audit, ORIGINAL


SOURCE=Path(__file__).with_name("receipt_WSD019.json")


class OriginalLexicalExposureAudits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipt=json.loads(SOURCE.read_text(encoding="utf-8"))

    def reject(self,fn,*,strict=False):
        altered=copy.deepcopy(self.receipt)
        fn(altered)
        with self.assertRaisesRegex(ValueError,"WSD019 audit:"):
            independent_audit(altered,strict_sha=strict,verify_git_sources=False)

    def test_exact_frozen_source_and_complete_redacted_receipt(self):
        report=audit_file(verify_git_sources=True)
        self.assertEqual(report["flags_audited"],1500)
        self.assertEqual(report["clean_test_cases"],999)
        self.assertEqual(report["train_unseen_both_forms"],552)
        self.assertFalse(report["per_word_memberships_independently_rederived"])
        self.assertEqual((report["word_correct"],report["char_correct"]),(542,569))
        self.assertTrue(report["code_git_source_pinned"])

    def test_original_focal_membership_flags_cannot_change(self):
        self.reject(lambda x:x["case_flags"]["test"][10].update(
            train_exposure=(
                "neither_seen" if x["case_flags"]["test"][10][
                    "train_exposure"] != "neither_seen" else "both_seen"
            )),strict=True)

    def test_source_word_or_raw_sentence_cannot_enter_receipt_schema(self):
        self.reject(lambda x:x["case_flags"]["test"][0].update(
            focus_original="private publisher lexical item"))

    def test_one_test_case_id_cannot_be_substituted(self):
        self.reject(lambda x:x["case_flags"]["test"][30].update(
            case_id="test:private"))

    def test_one_dev_flag_cannot_be_forced_to_false(self):
        self.reject(lambda x:x["case_flags"]["dev"][0].update(
            dev_any_seen=False))

    def test_invalid_integer_bool_and_exposure_names_rejected(self):
        self.reject(lambda x:x["case_flags"]["test"][10].update(
            router_both_compatible=1))
        self.reject(lambda x:x["case_flags"]["test"][10].update(
            train_exposure="probably_a_lemma"))

    def test_source_alignment_with_wsd014_old_trace_required(self):
        self.reject(lambda x:x["old_WSD014_traces_sha256"].update(
            test="0"*64))

    def test_source_hashes_and_git_code_pins_required(self):
        self.reject(lambda x:x["original_source_sha256"].update(
            **{"experiments/swewic_lexical_exposure/exposure.py":"0"*64}))

    def test_false_overall_positive_accuracy_improvement_rejected(self):
        self.reject(lambda x:x["scorecards"]["test_primary_clean"][
            "models"]["char_idf"].update(correct=999))

    def test_false_train_unseen_stratum_size_rejected(self):
        self.reject(lambda x:x["scorecards"][
            "test_clean_by_train_exposure"]["neither_seen"].update(n=500))

    def test_router_exclusions_cannot_be_relabeled(self):
        self.reject(lambda x:x["case_flags"]["test"][0].update(
            router_both_compatible=False))

    def test_retrained_model_promoted_or_removed_caveats_rejected(self):
        self.reject(lambda x:x.update(model_fit_or_selection=True))
        self.reject(lambda x:x.update(limitations=[]))

    def test_original_source_counts_and_scope_must_match(self):
        self.reject(lambda x:x.update(
            original_source_counts={"train":4486,"dev":500,"test":999}))
        self.reject(lambda x:x.update(scope="new_independent_swedish_test"))

    def test_rejected_receipt_rehash_cannot_override_full_original_sha(self):
        self.reject(lambda x:x["scorecards"]["test_primary_clean"][
            "models"]["word_idf"].update(correct=600),strict=True)

    def test_original_label_and_prediction_data_only_from_prior_pinned_wsd014(self):
        self.assertEqual(self.receipt["old_WSD014_traces_sha256"]["test"],
                         "5f59ad002a2a5b9b5bb5c6d318cbf90e8aaaef3dc2c96143a326f8ee26c2d17a")
        self.assertEqual(self.receipt["scorecards"]["test_primary_clean"][
            "models"]["char_idf"]["correct"],569)
        self.assertFalse(self.receipt["model_fit_or_selection"])


if __name__=="__main__":
    unittest.main()
