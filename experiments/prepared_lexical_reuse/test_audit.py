"""EXP031: fail-closed independent mutation controls for original receipt."""

import copy
import json
from pathlib import Path
import unittest

from audit import audit, inspect


DIR = Path(__file__).resolve().parent


class Exp031EvidenceAuditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipt = json.loads((DIR / "receipt_031.json").read_text())

    def test_exact_complete_original_receipt(self):
        result = inspect(self.receipt)
        self.assertTrue(result["met_preregistered_speedup_guard"])
        self.assertEqual(result["cohorts"], 4)
        self.assertEqual(result["paired_three_arm_rounds"], 36)
        self.assertEqual(result["raw_timing_samples"], 108)
        self.assertEqual(result["complete_public_equalities"], 440)
        self.assertEqual(result["saved_source_position_callbacks"], 456)

    def test_mutated_source_sha_rejected(self):
        bad = copy.deepcopy(self.receipt)
        bad["source_sha256"]["new_shared_factory"] = "0"*64
        with self.assertRaisesRegex(ValueError, "SHA"):
            inspect(bad)

    def test_incomplete_original_source_map_rejected(self):
        bad = copy.deepcopy(self.receipt)
        bad["source_sha256"].pop("snapshot")
        with self.assertRaisesRegex(ValueError, "sha256 pins"):
            inspect(bad)

    def test_historical_source_identity_rejected(self):
        bad = copy.deepcopy(self.receipt)
        bad["baseline_commit"] = "0"*40
        with self.assertRaisesRegex(ValueError, "identity"):
            inspect(bad)

    def test_fixture_mutation_rejected(self):
        bad = copy.deepcopy(self.receipt)
        bad["selected_cohort_sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError, "cohort identity"):
            inspect(bad)

    def test_missing_original_timing_rejected(self):
        bad = copy.deepcopy(self.receipt)
        bad["scenarios"][0]["timing_triplets_ns"].pop()
        with self.assertRaisesRegex(ValueError, "nine"):
            inspect(bad)

    def test_forged_median_without_original_pairs_rejected(self):
        bad = copy.deepcopy(self.receipt)
        for t in bad["scenarios"][0]["timing_triplets_ns"]:
            t["one_pass_ns"] += 1_000_000_000
        with self.assertRaisesRegex(ValueError, "median"):
            inspect(bad)

    def test_forged_physical_source_scan_savings_rejected(self):
        bad = copy.deepcopy(self.receipt)
        bad["scenarios"][0]["checks"]["source_callback_counts"]["one_pass"] -= 1
        with self.assertRaisesRegex(ValueError, "source scan counts"):
            inspect(bad)

    def test_false_exact_decision_parity_rejected(self):
        bad = copy.deepcopy(self.receipt)
        bad["scenarios"][1]["checks"]["full_decision_and_slice_equalities"] -= 1
        with self.assertRaisesRegex(ValueError, "parity"):
            inspect(bad)

    def test_forged_speedup_rejected(self):
        bad = copy.deepcopy(self.receipt)
        bad["scenarios"][1]["source_reuse_speedup"] = 10.0
        with self.assertRaisesRegex(ValueError, "summary"):
            inspect(bad)

    def test_incomplete_scenario_grid_rejected(self):
        bad = copy.deepcopy(self.receipt)
        bad["scenarios"].pop()
        with self.assertRaisesRegex(ValueError, "scenario count"):
            inspect(bad)

    def test_duplicate_scenario_rejected(self):
        bad = copy.deepcopy(self.receipt)
        bad["scenarios"][1] = copy.deepcopy(bad["scenarios"][0])
        with self.assertRaisesRegex(ValueError, "Scenario"):
            inspect(bad)

    def test_forged_promotion_rejected(self):
        bad = copy.deepcopy(self.receipt)
        bad["passes_frozen_reuse_guard"] = False
        with self.assertRaisesRegex(ValueError, "total original evidence"):
            inspect(bad)

    def test_malformed_cpu_affinity_rejected(self):
        bad = copy.deepcopy(self.receipt)
        bad["affinity_cores"] = [0,0]
        with self.assertRaisesRegex(ValueError, "CPU affinity"):
            inspect(bad)


if __name__ == "__main__":
    unittest.main()
