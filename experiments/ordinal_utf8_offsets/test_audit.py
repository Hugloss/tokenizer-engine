"""EXP040 audit mutation controls for independently pinned original receipts."""
import copy
import json
from pathlib import Path
import unittest

from experiments.ordinal_utf8_offsets.audit import (
    audit_bundle, audit_original,
)

HERE = Path(__file__).resolve().parent


class OrdinalReceiptAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = json.loads((HERE / "RECEIPTS_040.json").read_text())

    def test_exact_pinned_original_two_seed_success(self):
        result = audit_original()
        self.assertEqual(set(result), {"0", "123"})
        self.assertTrue(all(v > 1.05 for row in result.values() for v in row.values()))

    def test_single_unimportant_raw_sample_corruption_rejected(self):
        x = copy.deepcopy(self.bundle)
        x["receipts"][0]["receipt"]["runs"]["ascii"]["raw_ns"]["ordinal"][0] += 1
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_even_rehashed_raw_corruption_rejected(self):
        from experiments.ordinal_utf8_offsets.audit import digest
        x = copy.deepcopy(self.bundle)
        r = x["receipts"][1]["receipt"]
        r["runs"]["mixed"]["raw_ns"]["original"][0] += 1
        r["raw_timing_sha256"] = digest({
            name: value["raw_ns"] for name, value in r["runs"].items()
        })
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_forged_median_and_ratio_rejected(self):
        for key in ("median_ns", "original_over_ordinal"):
            x = copy.deepcopy(self.bundle)
            row = x["receipts"][0]["receipt"]["runs"]["swedish"]
            if key == "median_ns":
                row[key]["ordinal"] += 1
            else:
                row[key] += 0.1
            with self.subTest(key=key), self.assertRaises(ValueError):
                audit_bundle(x)

    def test_source_code_and_fixture_corruption_rejected(self):
        for field in ("fixture_sha256", "sources_sha256", "checkout", "python"):
            x = copy.deepcopy(self.bundle)
            x["receipts"][0]["receipt"][field] = "forged"
            with self.subTest(field=field), self.assertRaises(ValueError):
                audit_bundle(x)

    def test_seed_jobs_cannot_be_substituted(self):
        x = copy.deepcopy(self.bundle)
        x["receipts"][1]["job_id"] = x["receipts"][0]["job_id"]
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_source_identity_and_core_count_cannot_be_forged(self):
        for field, value in (("cpus", [0, 0]), ("cases", {})):
            x = copy.deepcopy(self.bundle)
            x["receipts"][1]["receipt"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                audit_bundle(x)


if __name__ == "__main__":
    unittest.main()
