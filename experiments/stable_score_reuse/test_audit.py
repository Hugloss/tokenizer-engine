"""Corrupt every type of EXP034 claim without rewriting original timings."""
import copy
import json
from pathlib import Path
import unittest

from audit import audit_data, audit_file


SOURCE = Path(__file__).with_name("receipt_034.json")


class ReceiptAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = json.loads(SOURCE.read_text(encoding="utf-8"))

    def corrupt_rejected(self, change):
        data = copy.deepcopy(self.original)
        change(data)
        with self.assertRaisesRegex(ValueError, "EXP034 receipt"):
            audit_data(data)

    def test_exact_frozen_receipt_and_source_recomputation(self):
        self.assertEqual(audit_file(check_sources=True, recompute=True),
                         {"arms": 3, "pairs": 27,
                          "source_checked": True, "work_recomputed": True})

    def test_nonmedian_raw_timing_corruption_rejected(self):
        self.corrupt_rejected(
            lambda d: d["arms"][0]["raw_pairs"][0].update(
                default_ns=d["arms"][0]["raw_pairs"][0]["default_ns"] + 12345))

    def test_forged_speedup_rejected(self):
        self.corrupt_rejected(
            lambda d: d["arms"][1].update(relative_speedup=5.0))

    def test_missing_round_rejected(self):
        self.corrupt_rejected(
            lambda d: d["arms"][2]["raw_pairs"].pop())

    def test_wrong_measurement_source_rejected(self):
        self.corrupt_rejected(
            lambda d: d.update(source_commit="0" * 40))

    def test_forged_fixture_sha_rejected(self):
        self.corrupt_rejected(
            lambda d: d["arms"][1].update(fixture_sha256="bad"))

    def test_forged_atomic_savings_rejected(self):
        self.corrupt_rejected(
            lambda d: d["arms"][2].update(reused_atomic_evaluations=1))

    def test_false_cpu_affinity_rejected(self):
        self.corrupt_rejected(
            lambda d: d.update(affinity=[0, 1, 2]))

    def test_wrong_arm_order_rejected(self):
        self.corrupt_rejected(
            lambda d: d["arms"].reverse())


if __name__ == "__main__":
    unittest.main()
