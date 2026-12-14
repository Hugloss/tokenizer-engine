"""WSD012: reject forged original public stress outcomes and source changes."""

import copy
import hashlib
import json
from pathlib import Path
import unittest

from audit import audit, inspect, canonical, HERE, PREDICTION_SHA, HEAD


class PublicTransferAuditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=json.loads((HERE/"receipt_WSD012_seed0.json").read_text())
        cls.b=json.loads((HERE/"receipt_WSD012_seed123.json").read_text())

    def test_both_original_subprocess_runs_match(self):
        for seed in ("0","123"):
            with self.subTest(seed=seed):
                result=audit(HERE/f"receipt_WSD012_seed{seed}.json")
                self.assertEqual(result["source_commit"],HEAD)
                self.assertEqual(result["public_cases"],56)
                self.assertEqual(result["supported"],14)
                self.assertEqual(result["unsupported"],42)
                self.assertEqual(result["all_case_correct"],19)
                self.assertEqual(result["supported_correct"],12)
                self.assertEqual(result["abstain_controls_correct"],10)
                self.assertEqual(result["selected_wrong"],0)
        left={k:v for k,v in self.a.items() if k!="hash_seed"}
        right={k:v for k,v in self.b.items() if k!="hash_seed"}
        self.assertEqual(left,right)
        self.assertEqual(self.a["full_prediction_sha256"],PREDICTION_SHA)

    def test_original_errors_are_preserved(self):
        selected=[x for x in self.a["all_original_predictions"]
                  if x["supported"] and not x["gold_correct"]]
        self.assertEqual(
            [(x["id"],x["predicted_sense"],x["reason"]) for x in selected],
            [("sv-fil-01",None,"low_support"),
             ("sv-handduk-01",None,"low_support")]
        )

    def test_one_unselected_raw_case_changed_rejected(self):
        bad=copy.deepcopy(self.a)
        bad["all_original_predictions"][24]["reason"]="forged"
        with self.assertRaisesRegex(ValueError,"SHA pin"):
            inspect(bad)

    def test_truncated_unsupported_cases_rejected(self):
        bad=copy.deepcopy(self.a)
        bad["all_original_predictions"].pop()
        with self.assertRaisesRegex(ValueError,"unfiltered"):
            inspect(bad)

    def test_invented_selected_sense_rejected(self):
        bad=copy.deepcopy(self.b)
        bad["all_original_predictions"][0]["predicted_sense"]="invented"
        with self.assertRaisesRegex(ValueError,"SHA pin"):
            inspect(bad)

    def test_forged_gold_and_internal_digest_still_rejected(self):
        bad=copy.deepcopy(self.a)
        bad["all_original_predictions"][0]["original_gold_sense"]="invented"
        bad["full_prediction_sha256"]=hashlib.sha256(
            canonical(bad["all_original_predictions"])).hexdigest()
        with self.assertRaisesRegex(ValueError,"SHA pin"):
            inspect(bad)

    def test_forged_source_identity_rejected(self):
        bad=copy.deepcopy(self.a)
        bad["case_source_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"source mismatch"):
            inspect(bad)

    def test_forged_accuracy_summary_rejected(self):
        bad=copy.deepcopy(self.a)
        bad["scores"]["unchanged_wsd010"]["correct"]=56
        with self.assertRaisesRegex(ValueError,"score was corrupted"):
            inspect(bad)

    def test_seed_and_source_hash_mutation_rejected(self):
        bad=copy.deepcopy(self.b)
        bad["hash_seed"]="unknown"
        with self.assertRaisesRegex(ValueError,"identity changed"):
            inspect(bad)
        bad=copy.deepcopy(self.a)
        bad["source_sha256"]["src/tokenizer_engine/contextual_cues.py"]="0"*64
        with self.assertRaisesRegex(ValueError,"Git source SHA"):
            inspect(bad)


if __name__=="__main__":
    unittest.main()
