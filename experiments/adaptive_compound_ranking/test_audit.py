"""EXP028: reject corrupted source identities, timings and false promotion."""

import copy
import json
from pathlib import Path
import unittest

from audit import audit, inspect


DIR = Path(__file__).resolve().parent


class ReceiptAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = json.loads((DIR / "receipt_028_initial.json").read_text())
        cls.unplanned = json.loads((DIR / "receipt_028_unplanned_replication.json").read_text())
        cls.fastpath = json.loads((DIR / "receipt_028_empty_fastpath.json").read_text())

    def test_all_three_original_receipts_are_source_pinned(self):
        for receipt in (self.original, self.unplanned, self.fastpath):
            result = inspect(receipt)
            self.assertEqual(result["complete_public_parity_checks"], 2192)
            self.assertEqual(result["triplets"], 45)
            self.assertEqual(result["raw_timing_samples"], 135)
            self.assertFalse(result["met_preregistered_mixed_guard"])
            self.assertGreater(result["dense_speedup_vs_original"], 5)

    def test_initial_and_unplanned_repeat_identical_source_hashes(self):
        self.assertEqual(self.original["source_sha256"],
                         self.unplanned["source_sha256"])
        self.assertNotEqual(self.original["source_sha256"]["adaptive"],
                            self.fastpath["source_sha256"]["adaptive"])

    def test_source_hash_corruption_rejected(self):
        forged = copy.deepcopy(self.fastpath)
        forged["source_sha256"]["adaptive"] = "0"*64
        with self.assertRaisesRegex(ValueError, "checksum"):
            inspect(forged)

    def test_baseline_identity_corruption_rejected(self):
        forged = copy.deepcopy(self.fastpath)
        forged["baseline_commit"] = "0"*40
        with self.assertRaisesRegex(ValueError, "identity"):
            inspect(forged)

    def test_frozen_fixture_corruption_rejected(self):
        forged = copy.deepcopy(self.original)
        forged["fixture_sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError, "fixture"):
            inspect(forged)

    def test_threshold_change_rejected(self):
        forged = copy.deepcopy(self.original)
        forged["admission"]["min_edges"] = 25
        with self.assertRaisesRegex(ValueError, "threshold"):
            inspect(forged)

    def test_missing_original_timing_triplet_rejected(self):
        forged = copy.deepcopy(self.fastpath)
        forged["scenarios"][0]["timing_triplets_ns"].pop()
        with self.assertRaisesRegex(ValueError, "nine"):
            inspect(forged)

    def test_hidden_raw_time_change_rejected(self):
        forged = copy.deepcopy(self.fastpath)
        for t in forged["scenarios"][0]["timing_triplets_ns"]:
            t["adaptive_ns"] += 1_000_000_000
        with self.assertRaisesRegex(ValueError, "median"):
            inspect(forged)

    def test_forged_complete_parity_rejected(self):
        forged = copy.deepcopy(self.fastpath)
        forged["scenarios"][1]["full_baseline_adaptive_parity"] -= 1
        with self.assertRaisesRegex(ValueError, "parity"):
            inspect(forged)

    def test_false_promotion_rejected(self):
        forged = copy.deepcopy(self.fastpath)
        forged["met_preregistered_mixed_guard"] = True
        with self.assertRaisesRegex(ValueError, "misreported"):
            inspect(forged)

    def test_malformed_cpu_affinity_rejected(self):
        forged = copy.deepcopy(self.original)
        forged["affinity_cores"] = [0,0]
        with self.assertRaisesRegex(ValueError, "CPU affinity"):
            inspect(forged)

    def test_scenario_replacement_rejected(self):
        forged = copy.deepcopy(self.fastpath)
        forged["scenarios"][0] = copy.deepcopy(forged["scenarios"][1])
        with self.assertRaisesRegex(ValueError, "Scenario"):
            inspect(forged)


if __name__ == "__main__":
    unittest.main()
