"""Fail-closed independent mutation checks of EXP027 archived receipts."""

import copy
import json
from pathlib import Path
import unittest

from audit import audit_object


ROOT = Path(__file__).resolve().parent


class Exp027EvidenceAuditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.default = json.loads(
            (ROOT / "receipt_027_default_candidate.json").read_text()
        )
        cls.opt_in = json.loads(
            (ROOT / "receipt_027_opt_in.json").read_text()
        )

    def test_both_original_runs_have_all_pairs_and_exact_parity(self):
        for receipt in (self.default, self.opt_in):
            result = audit_object(receipt)
            self.assertEqual(result["complete_exact_output_comparisons"], 1096)
            self.assertEqual(result["timing_pairs"], 45)
            self.assertEqual(result["raw_timings"], 90)
            self.assertGreater(result["dense_speedup"], 6)
            self.assertFalse(result["default_adoption_guard_passed"])
        self.assertEqual(audit_object(self.opt_in)["variant"], "opt_in")

    def test_source_pin_change_rejected(self):
        forged = copy.deepcopy(self.opt_in)
        forged["candidate_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "source hash"):
            audit_object(forged)

    def test_hidden_default_mutation_claim_rejected(self):
        forged = copy.deepcopy(self.opt_in)
        forged["original_default_unchanged"] = False
        with self.assertRaisesRegex(ValueError, "default-source"):
            audit_object(forged)

    def test_default_candidate_cannot_claim_opt_in(self):
        forged = copy.deepcopy(self.default)
        forged["variant"] = "opt_in"
        with self.assertRaisesRegex(ValueError, "Protocol or source"):
            audit_object(forged)

    def test_full_fixture_pin_change_rejected(self):
        forged = copy.deepcopy(self.default)
        forged["fixture_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "fixture"):
            audit_object(forged)

    def test_partial_original_times_rejected(self):
        forged = copy.deepcopy(self.opt_in)
        forged["scenarios"][0]["timing_pairs_ns"].pop()
        with self.assertRaisesRegex(ValueError, "nine paired"):
            audit_object(forged)

    def test_altered_raw_times_are_not_masked_by_old_median(self):
        forged = copy.deepcopy(self.opt_in)
        for pair in forged["scenarios"][0]["timing_pairs_ns"]:
            pair["candidate_ns"] += 1_000_000_000
        with self.assertRaisesRegex(ValueError, "summary"):
            audit_object(forged)

    def test_forged_exact_parity_count_rejected(self):
        forged = copy.deepcopy(self.default)
        forged["scenarios"][1]["exact_parity_cases"] -= 1
        with self.assertRaisesRegex(ValueError, "cohort"):
            audit_object(forged)

    def test_duplicate_scenario_rejected(self):
        forged = copy.deepcopy(self.opt_in)
        forged["scenarios"][2] = copy.deepcopy(forged["scenarios"][1])
        with self.assertRaisesRegex(ValueError, "Scenario"):
            audit_object(forged)

    def test_malformed_cpu_affinity_rejected(self):
        forged = copy.deepcopy(self.opt_in)
        forged["affinity_cores"] = [0, 0]
        with self.assertRaisesRegex(ValueError, "CPU affinity"):
            audit_object(forged)


if __name__ == "__main__":
    unittest.main()
