"""EXP050: corruption controls on complete original controlled meaning evidence."""

import copy
import hashlib
import json
from pathlib import Path
import unittest

from audit import audit, inspect, canonical, HERE, MEASURED_HEAD, ORIGINAL_OUTCOME_SHA


class Exp050OriginalAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=json.loads((HERE/"receipt_WSD010_seed0.json").read_text())
        cls.b=json.loads((HERE/"receipt_WSD010_seed123.json").read_text())

    def test_both_original_subprocess_outcomes_unmodified(self):
        for seed in ("0","123"):
            with self.subTest(seed=seed):
                result=audit(HERE/f"receipt_WSD010_seed{seed}.json")
                self.assertEqual(result["source_commit_tested"],MEASURED_HEAD)
                self.assertEqual(result["cases"],44)
                self.assertEqual(result["rules"],29)
                self.assertEqual(result["anchored_correct"],42)
                self.assertEqual(result["global_correct"],28)
                self.assertEqual(result["anchored_multi_correct"],15)
                self.assertEqual(result["global_multi_correct"],1)
                self.assertEqual(result["anchored_abstentions_correct"],8)
                self.assertTrue(result["preregistered_guard_passed"])
        self.assertEqual(self.a,self.b)
        self.assertEqual(self.a["outcomes_sha256"],ORIGINAL_OUTCOME_SHA)

    def test_all_original_negative_predictions_are_preserved(self):
        missed=[(r["id"],r["gold"],r["anchored"])
                for r in self.a["full_original_outcomes"]
                if r["gold"]!=r["anchored"]]
        self.assertEqual(missed,[
            ("a050-001-fil","computer_file",None),
            ("a050-011-fil","computer_file",None),
        ])
        self.assertEqual(self.a["scores"]["anchored"]["answerable_coverage"],34/36)

    def test_changed_original_source_checkout_rejected(self):
        bad=copy.deepcopy(self.a)
        bad["checkout"]="0"*40
        with self.assertRaisesRegex(ValueError,"identity"):
            inspect(bad)

    def test_changed_model_code_source_sha_rejected(self):
        bad=copy.deepcopy(self.a)
        bad["source_sha256"]["src/tokenizer_engine/contextual_cues.py"]="0"*64
        with self.assertRaisesRegex(ValueError,"Git blob"):
            inspect(bad)

    def test_changed_rule_source_sha_rejected(self):
        bad=copy.deepcopy(self.a)
        bad["rule_source_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"identity"):
            inspect(bad)

    def test_removed_original_prediction_rejected(self):
        bad=copy.deepcopy(self.a)
        bad["full_original_outcomes"].pop()
        with self.assertRaisesRegex(ValueError,"complete raw"):
            inspect(bad)

    def test_mutated_noninitial_prediction_rejected_by_exact_pin(self):
        bad=copy.deepcopy(self.a)
        bad["full_original_outcomes"][-2]["anchored"]=None
        with self.assertRaisesRegex(ValueError,"predictions SHA"):
            inspect(bad)

    def test_forged_gold_rejected_even_with_recomputed_internal_digest(self):
        bad=copy.deepcopy(self.a)
        bad["full_original_outcomes"][1]["gold"]="drive"
        bad["outcomes_sha256"]=hashlib.sha256(
            canonical(bad["full_original_outcomes"])).hexdigest()
        with self.assertRaisesRegex(ValueError,"predictions SHA"):
            inspect(bad)

    def test_forged_coverage_rejected(self):
        bad=copy.deepcopy(self.a)
        bad["scores"]["anchored"]["answerable_coverage"]=1
        with self.assertRaisesRegex(ValueError,"accuracy/coverage"):
            inspect(bad)

    def test_forged_multioccurrence_guard_rejected(self):
        bad=copy.deepcopy(self.a)
        bad["preregistered_guard_passed"]=False
        with self.assertRaisesRegex(ValueError,"contrast/abstention"):
            inspect(bad)

    def test_corrupted_utf8_cue_offset_rejected(self):
        bad=copy.deepcopy(self.a)
        row=next(x for x in bad["full_original_outcomes"]
                 if x["matched_cues"])
        row["matched_cues"][0]["byte_end"]+=1
        with self.assertRaisesRegex(ValueError,"predictions SHA"):
            inspect(bad)

    def test_changed_unreviewed_candidate_id_rejected(self):
        bad=copy.deepcopy(self.a)
        bad["full_original_outcomes"][0]["anchored"]="invented"
        with self.assertRaisesRegex(ValueError,"predictions SHA"):
            inspect(bad)


if __name__=="__main__":
    unittest.main()
