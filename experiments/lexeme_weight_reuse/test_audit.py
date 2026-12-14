"""Mutation controls: EXP026 receipt identity and complete evidence are required."""

import copy
import json
from pathlib import Path
import unittest

from audit import audit, audit_object


HERE = Path(__file__).parent


class ReceiptAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.first = json.loads((HERE / "receipt_026_initial.json").read_text())
        cls.second = json.loads((HERE / "receipt_026_pickle_fixed.json").read_text())

    def test_both_original_receipts_are_accepted(self):
        for receipt in (self.first, self.second):
            checked = audit_object(receipt)
            self.assertEqual(checked["exact_output_comparisons"], 1096)
            self.assertEqual(checked["paired_rounds"], 45)
            self.assertEqual(checked["raw_timings"], 90)
            self.assertFalse(checked["frozen_threshold_passed"])

    def test_changed_source_pin_fails(self):
        mutated = copy.deepcopy(self.first)
        mutated["candidate_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "source"):
            audit_object(mutated)

    def test_changed_fixture_pin_fails(self):
        mutated = copy.deepcopy(self.first)
        mutated["fixture_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "fixture"):
            audit_object(mutated)

    def test_missing_original_pair_fails(self):
        mutated = copy.deepcopy(self.first)
        mutated["scenarios"][0]["timing_pairs_ns"].pop()
        with self.assertRaisesRegex(ValueError, "nine"):
            audit_object(mutated)

    def test_changed_pair_without_aggregate_update_fails(self):
        mutated = copy.deepcopy(self.first)
        for pair in mutated["scenarios"][0]["timing_pairs_ns"]:
            pair["candidate_ns"] += 1_000_000_000
        with self.assertRaisesRegex(ValueError, "aggregate"):
            audit_object(mutated)

    def test_invalid_cohort_and_parity_fails(self):
        mutated = copy.deepcopy(self.second)
        mutated["scenarios"][1]["exact_parity_cases"] -= 1
        with self.assertRaisesRegex(ValueError, "cohort"):
            audit_object(mutated)

    def test_synthetic_promotion_is_not_inferred(self):
        checked = audit(HERE / "receipt_026_pickle_fixed.json")
        self.assertFalse(checked["frozen_threshold_passed"])


if __name__ == "__main__":
    unittest.main()
