"""EXP035: mutation controls for all original crossover timing and memory."""

import copy
import json
from pathlib import Path
import unittest

from audit import audit, inspect


DIR=Path(__file__).resolve().parent


class Exp035ReceiptAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=json.loads((DIR/"receipt_035.json").read_text())

    def test_complete_source_pinned_original_result(self):
        outcome=audit(DIR/"receipt_035.json")
        self.assertEqual(outcome["original_timing_samples"],154)
        self.assertEqual(outcome["exact_public_equalities"],718)
        self.assertEqual(outcome["original_scenarios"],11)
        self.assertEqual(outcome["both_cohort_crossover_factor"],2)
        self.assertEqual(outcome["memory_cohorts"],6)
        self.assertLess(outcome["sparse_unique_control"],1)
        self.assertLess(outcome["weak_repeat_control"],1.05)

    def test_changed_source_commit_fails(self):
        data=copy.deepcopy(self.raw)
        data["candidate_commit"]="0"*40
        with self.assertRaisesRegex(ValueError,"source"):
            inspect(data)

    def test_changed_source_digest_fails(self):
        data=copy.deepcopy(self.raw)
        path="src/tokenizer_engine/streaming_batch.py"
        data["source_sha256"][path]="0"*64
        with self.assertRaisesRegex(ValueError,"SHA"):
            inspect(data)

    def test_truncated_weak_repeat_fails(self):
        data=copy.deepcopy(self.raw)
        data["scenarios"].pop()
        with self.assertRaisesRegex(ValueError,"scenario"):
            inspect(data)

    def test_changed_unique_control_median_fails(self):
        data=copy.deepcopy(self.raw)
        data["scenarios"][0]["batch_median_ns"]+=1
        with self.assertRaisesRegex(ValueError,"medians"):
            inspect(data)

    def test_missing_original_timing_sample_fails(self):
        data=copy.deepcopy(self.raw)
        data["scenarios"][3]["timing_pairs_ns"].pop()
        with self.assertRaisesRegex(ValueError,"timings"):
            inspect(data)

    def test_forged_source_callback_savings_fail(self):
        data=copy.deepcopy(self.raw)
        data["scenarios"][6]["batch_source_callbacks"]=0
        with self.assertRaisesRegex(ValueError,"callback"):
            inspect(data)

    def test_missing_original_memory_control_fails(self):
        data=copy.deepcopy(self.raw)
        data["scenarios"][0]["separate_untimed_memory"]=None
        with self.assertRaisesRegex(ValueError,"allocation"):
            inspect(data)

    def test_forged_source_allocation_fails(self):
        data=copy.deepcopy(self.raw)
        data["scenarios"][3]["separate_untimed_memory"]={
            "direct_peak_python_bytes":-1,
            "batch_peak_python_bytes":2,
        }
        with self.assertRaisesRegex(ValueError,"allocation"):
            inspect(data)

    def test_forged_descriptive_crossover_fails(self):
        data=copy.deepcopy(self.raw)
        data["both_cohort_first_gain_factor"]=1
        with self.assertRaisesRegex(ValueError,"crossover"):
            inspect(data)

    def test_modified_raw_weak_control_fails(self):
        data=copy.deepcopy(self.raw)
        for sample in data["scenarios"][-1]["timing_pairs_ns"]:
            sample["batch_ns"]+=1_000_000
        with self.assertRaisesRegex(ValueError,"medians"):
            inspect(data)


if __name__=="__main__":
    unittest.main()
