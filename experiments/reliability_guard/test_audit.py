"""Tamper/replay controls independent from WSD004 model predictions."""

from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from experiments.reliability_guard.audit import (
    RECEIPT, audit_data, audit_receipt,
)


class WSD004AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = json.loads(RECEIPT.read_text(encoding="utf-8"))

    def test_exact_frozen_receipt_and_source_identifiers(self):
        self.assertTrue(audit_receipt())

    def test_one_unreported_confidence_tamper_fails_byte_pin(self):
        modified = deepcopy(self.original)
        modified["cohorts"]["heldout"][0]["observations"][7]["confidence"] += 0.00001
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "changed.json"
            path.write_text(json.dumps(modified, indent=2) + "\n",
                            encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "receipt byte identity"):
                audit_receipt(path)

    def test_modified_gold_and_case_identifiers_fail_independent_fixture(self):
        for field, value in (("gold", "demolition"),
                             ("case_id", "test-tampered")):
            modified = deepcopy(self.original)
            modified["cohorts"]["heldout"][0]["observations"][0][field] = value
            with self.assertRaises(ValueError):
                audit_data(modified, check_source=False)

    def test_modified_signal_identity_cannot_pass(self):
        modified = deepcopy(self.original)
        modified["cohorts"]["heldout"][1]["observations"][5][
            "signal_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "raw evidence identity"):
            audit_data(modified, check_source=False)

    def test_fabricated_guarded_selection_fails(self):
        modified = deepcopy(self.original)
        for observation in modified["cohorts"]["heldout"][0]["observations"]:
            if observation["guarded_choice"] is None:
                observation["guarded_choice"] = "travel"
                break
        with self.assertRaises(ValueError):
            audit_data(modified, check_source=False)

    def test_mutated_summary_error_and_coverage_fail(self):
        for field, value in (("guarded_unsafe", 99),
                             ("guarded_coverage", 0.99)):
            modified = deepcopy(self.original)
            modified["cohorts"]["heldout"][1][field] = value
            with self.assertRaises(ValueError):
                audit_data(modified, check_source=False)

    def test_source_file_identity_fails(self):
        modified = deepcopy(self.original)
        modified["model_blob_sha"] = "0" * 40
        with self.assertRaisesRegex(ValueError, "source identity"):
            audit_data(modified)


if __name__ == "__main__":
    unittest.main()
