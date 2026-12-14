"""EXP030: independent evidence corruption controls and original guard semantics."""

import copy
import json
from pathlib import Path
import unittest

from audit import audit, inspect


DIR = Path(__file__).resolve().parent


class Exp030ReceiptAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.first = json.loads((DIR / "receipt_030_initial.json").read_text())
        cls.amended = json.loads((DIR / "receipt_030_early_promotion.json").read_text())

    def test_exact_frozen_receipts_and_distinct_guard_outcomes(self):
        old = inspect(self.first)
        new = inspect(self.amended)
        self.assertEqual(old["raw_timing_samples"], 189)
        self.assertEqual(new["raw_timing_samples"], 216)
        self.assertEqual(old["complete_public_parity_checks"], 3312)
        self.assertEqual(new["complete_public_parity_checks"], 4464)
        self.assertFalse(old["met_preregistered_mixed_guard"])
        self.assertTrue(new["met_preregistered_mixed_guard"])
        self.assertGreater(old["dense_speedup_vs_original"], 5)
        self.assertGreater(new["dense_speedup_vs_original"], 5)

    def test_false_promotion_of_initial_variant_rejected(self):
        forged = copy.deepcopy(self.first)
        forged["met_preregistered_mixed_guard"] = True
        with self.assertRaisesRegex(ValueError, "guard"):
            inspect(forged)

    def test_false_failure_of_amended_variant_rejected(self):
        forged = copy.deepcopy(self.amended)
        forged["met_preregistered_mixed_guard"] = False
        with self.assertRaisesRegex(ValueError, "guard"):
            inspect(forged)

    def test_candidate_source_hash_mutation_rejected(self):
        forged = copy.deepcopy(self.amended)
        forged["source_sha256"]["streaming"] = "0"*64
        with self.assertRaisesRegex(ValueError, "checksum"):
            inspect(forged)

    def test_baseline_identity_mutation_rejected(self):
        forged = copy.deepcopy(self.first)
        forged["baseline_commit"] = "0"*40
        with self.assertRaisesRegex(ValueError, "identity"):
            inspect(forged)

    def test_changed_promotion_threshold_rejected(self):
        forged = copy.deepcopy(self.amended)
        forged["promotion"]["min_bucket_size"] = 8
        with self.assertRaisesRegex(ValueError, "threshold"):
            inspect(forged)

    def test_corrupted_heldout_digest_rejected(self):
        forged = copy.deepcopy(self.amended)
        forged["fixture_sha256"]["independent_holdout"] = "0"*64
        with self.assertRaisesRegex(ValueError, "fixture"):
            inspect(forged)

    def test_truncated_timing_pairs_rejected(self):
        forged = copy.deepcopy(self.amended)
        forged["scenarios"][-1]["timing_triplets_ns"].pop()
        with self.assertRaisesRegex(ValueError, "nine"):
            inspect(forged)

    def test_mutated_raw_times_not_hidden_by_saved_medians(self):
        forged = copy.deepcopy(self.first)
        for t in forged["scenarios"][0]["timing_triplets_ns"]:
            t["streaming_ns"] += 1_000_000_000
        with self.assertRaisesRegex(ValueError, "median"):
            inspect(forged)

    def test_missing_full_output_comparisons_rejected(self):
        forged = copy.deepcopy(self.amended)
        forged["scenarios"][1]["full_baseline_streaming_parity"] -= 1
        with self.assertRaisesRegex(ValueError, "parity"):
            inspect(forged)

    def test_duplicate_scenario_rejected(self):
        forged = copy.deepcopy(self.amended)
        forged["scenarios"][2] = copy.deepcopy(forged["scenarios"][1])
        with self.assertRaisesRegex(ValueError, "Scenario"):
            inspect(forged)

    def test_malformed_cpu_affinity_rejected(self):
        forged = copy.deepcopy(self.first)
        forged["affinity_cores"] = [0,0]
        with self.assertRaisesRegex(ValueError, "CPU affinity"):
            inspect(forged)

    def test_negative_original_guard_not_inferred_from_positive_rows(self):
        self.assertGreater(
            self.first["guard_metrics"]["dense_speedup_vs_original"], 5
        )
        self.assertLess(
            self.first["guard_metrics"]["dense_fraction_of_bounded_speed"], 0.90
        )
        self.assertFalse(audit(DIR / "receipt_030_initial.json")["met_preregistered_mixed_guard"])


if __name__ == "__main__":
    unittest.main()
