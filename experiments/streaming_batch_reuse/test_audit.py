"""EXP033 mutation tests against complete original cold-batch timing receipt."""

import copy
import json
from pathlib import Path
import unittest

from audit import audit, inspect


DIR=Path(__file__).resolve().parent


class Exp033ReceiptAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=json.loads((DIR/"receipt_033.json").read_text())

    def test_complete_original_receipt_audits(self):
        outcome=audit(DIR/"receipt_033.json")
        self.assertEqual(outcome["full_original_timing_samples"],70)
        self.assertEqual(outcome["exact_public_comparisons"],408)
        self.assertTrue(outcome["meets_repeated_guard"])
        self.assertLess(outcome["original_unique_control"],1.0)

    def test_changed_source_commit_rejected(self):
        row=copy.deepcopy(self.raw)
        row["candidate_commit"]="0"*40
        with self.assertRaisesRegex(ValueError,"identity"):
            inspect(row)

    def test_changed_candidate_source_hash_rejected(self):
        row=copy.deepcopy(self.raw)
        row["source_sha256"]["src/tokenizer_engine/streaming_batch.py"]="0"*64
        with self.assertRaisesRegex(ValueError,"hash"):
            inspect(row)

    def test_truncated_timing_pair_rejected(self):
        row=copy.deepcopy(self.raw)
        row["scenarios"][0]["timing_pairs_ns"].pop()
        with self.assertRaisesRegex(ValueError,"timing"):
            inspect(row)

    def test_changed_original_median_rejected(self):
        row=copy.deepcopy(self.raw)
        row["scenarios"][1]["batch_median_ns"]+=1
        with self.assertRaisesRegex(ValueError,"median"):
            inspect(row)

    def test_forged_source_callback_savings_rejected(self):
        row=copy.deepcopy(self.raw)
        row["scenarios"][0]["batch_source_callbacks"]=0
        with self.assertRaisesRegex(ValueError,"callbacks"):
            inspect(row)

    def test_unique_control_timings_are_audited_not_discarded(self):
        row=copy.deepcopy(self.raw)
        for sample in row["scenarios"][-1]["timing_pairs_ns"]:
            sample["batch_ns"]+=1_000_000
        with self.assertRaisesRegex(ValueError,"median"):
            inspect(row)

    def test_missing_unique_control_rejected(self):
        row=copy.deepcopy(self.raw)
        row["scenarios"].pop()
        with self.assertRaisesRegex(ValueError,"scenario"):
            inspect(row)

    def test_forged_pass_gate_rejected(self):
        row=copy.deepcopy(self.raw)
        row["repeated_cohorts_pass_guard"]=False
        with self.assertRaisesRegex(ValueError,"guard"):
            inspect(row)


if __name__=="__main__":
    unittest.main()
