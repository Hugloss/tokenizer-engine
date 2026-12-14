"""WSD007 exact source-free receipt tamper and recomputed paired p controls."""
from copy import deepcopy
from fractions import Fraction
import json
from pathlib import Path
import tempfile
import unittest

from experiments.swewic_paired_comparison.audit import (
    RECEIPT, EXPECTED_SHA256, check_record, read_original,
    exact_binomial_tail,
)


class WSD007AuditorControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=read_original()

    def test_exact_frozen_receipt_and_source_replay(self):
        result=check_record(self.original)
        self.assertEqual((result["total"],result["first_only_correct"],
                          result["second_only_correct"]),(999,179,183))
        self.assertGreater(result["exact_two_sided_p"],0.8)

    def test_exact_fraction_independently_recomputed(self):
        x=exact_binomial_tail(179,183)
        self.assertIsInstance(x,Fraction)
        self.assertEqual(str(x.numerator),
                         self.original["exact_two_sided_p_numerator"])
        self.assertEqual(str(x.denominator),
                         self.original["exact_two_sided_p_denominator"])
        self.assertAlmostEqual(float(x),0.8747397248974316)

    def test_changed_raw_receipt_byte_cannot_pass(self):
        with tempfile.TemporaryDirectory() as work:
            path=Path(work)/"changed.json"
            path.write_bytes(RECEIPT.read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"original source-free receipt"):
                read_original(path)

    def test_fabricated_paired_superiority_is_rejected(self):
        changed=deepcopy(self.original)
        changed["exact_two_sided_p_float"]=0.00001
        with self.assertRaisesRegex(ValueError,"paired test arithmetic"):
            check_record(changed,verify_sources=False)
        changed=deepcopy(self.original)
        changed["cross_study_superiority_promoted"]=True
        with self.assertRaisesRegex(ValueError,"post hoc limitations"):
            check_record(changed,verify_sources=False)

    def test_omitting_unfavorable_joint_cases_fails(self):
        changed=deepcopy(self.original)
        changed["both_wrong"]-=1
        with self.assertRaisesRegex(ValueError,"outcome conservation"):
            check_record(changed,verify_sources=False)
        changed=deepcopy(self.original)
        changed["first_only_correct"]+=1
        with self.assertRaises(ValueError):
            check_record(changed,verify_sources=False)

    def test_cannot_relabel_source_model_or_clean_cohort(self):
        for key,value in (
            ("zip_sha256","0"*64),
            ("clean_case_ids_sha256","0"*64),
            ("baseline_first_frozen_model_sha256","0"*64),
            ("baseline_second_git_blob","0"*40),
        ):
            changed=deepcopy(self.original); changed[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                check_record(changed,verify_sources=False)

    def test_cannot_claim_new_tuning_or_distribute_corpus(self):
        for key,value in (
            ("new_test_threshold_tuning",True),
            ("publisher_original_sentences_or_weights_committed",True),
            ("new_model_fits_for_selection",1),
            ("joint_selected",998),
        ):
            changed=deepcopy(self.original);changed[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                check_record(changed,verify_sources=False)

    def test_original_metadata_retained_not_relabeled_as_level_three(self):
        result=check_record(self.original,verify_sources=False)
        self.assertEqual(result["status"],
                         "verified_exploratory_same_case_no_model_promotion")
        self.assertEqual(result["original_receipt_sha256"],EXPECTED_SHA256)
        self.assertEqual(self.original["new_model_fits_for_selection"],0)


if __name__=="__main__":
    unittest.main()
