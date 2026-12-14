"""Original source-readiness receipt mutation and provenance controls."""

from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from experiments.swewic_evaluation.audit_receipt import (
    RECEIPT, audit_data, audit_receipt,
)


class SourceReceiptAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = json.loads(RECEIPT.read_text(encoding="utf-8"))

    def test_exact_frozen_receipt_and_source_code_blobs(self):
        self.assertTrue(audit_receipt())

    def test_single_value_tamper_fails_full_byte_pin(self):
        modified = deepcopy(self.original)
        modified["observed"]["exact_focus_overlap"]["dev__test"] += 1
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "tampered.json"
            path.write_text(json.dumps(modified, indent=2) + "\n",
                            encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "receipt byte identity"):
                audit_receipt(path)

    def test_clean_test_denominator_or_label_fabrication_rejected(self):
        for path, fake in (
            (("clean_test_case_count",), 1000),
            (("router_eligible_clean_test_count",), 999),
            (("clean_test_label_counts", "different_sense"), 500),
            (("semantic_model_evaluated",), True),
            (("unrestricted_test_qualified",), True),
        ):
            modified = deepcopy(self.original)
            target = modified["observed"]
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = fake
            with self.assertRaises(ValueError):
                audit_data(modified, source_check=False)

    def test_cross_split_duplicate_cannot_be_deleted_from_receipt(self):
        modified = deepcopy(self.original)
        modified["observed"]["exact_pair_overlap"]["dev__test"] = 0
        with self.assertRaisesRegex(ValueError, "overlap"):
            audit_data(modified, source_check=False)

    def test_source_code_tamper_detected(self):
        modified = deepcopy(self.original)
        modified["code_blob_sha256_ids"]["source_preflight"] = "0"*40
        with self.assertRaisesRegex(ValueError, "source Git blob mismatch"):
            audit_data(modified)

    def test_zip_source_hash_tamper_rejected(self):
        modified = deepcopy(self.original)
        modified["observed"]["zip_sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError, "ZIP SHA"):
            audit_data(modified, source_check=False)


if __name__ == "__main__":
    unittest.main()
