"""Tamper-detection controls for the frozen synthetic timing receipt."""

from copy import deepcopy
import json
import unittest

from experiments.context_reuse.audit import RECEIPT, audit_data, audit_receipt


class ReceiptAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = json.loads(RECEIPT.read_text(encoding="utf-8"))

    def test_exact_receipt_and_source_blobs(self):
        self.assertTrue(audit_receipt())

    def test_modified_one_timing_cannot_pass(self):
        changed = deepcopy(self.original)
        changed["measurement"]["mentions"]["second_ns"][0] += 100
        # The median need not change, so replay must also validate the
        # full raw pair hash in a future source-pinned audit.
        changed["measurement"]["mentions"]["second_median_ns"] += 1
        with self.assertRaisesRegex(ValueError, "median mismatch"):
            audit_data(changed, check_source=False)

    def test_mutated_repetition_and_workload_fail(self):
        for key, value in (("seed", 22), ("templates", 1501), ("repetitions", 8)):
            changed = deepcopy(self.original)
            changed["measurement"][key] = value
            with self.assertRaises(ValueError):
                audit_data(changed, check_source=False)

    def test_invalid_nonpositive_duration_rejected(self):
        changed = deepcopy(self.original)
        changed["measurement"]["construction"]["first_ns"][2] = 0
        with self.assertRaises(ValueError):
            audit_data(changed, check_source=False)

    def test_modified_source_identity_rejected(self):
        changed = deepcopy(self.original)
        changed["benchmark_file_blob_sha"] = "0" * 40
        with self.assertRaisesRegex(ValueError, "benchmark source identity"):
            audit_data(changed)


if __name__ == "__main__":
    unittest.main()
