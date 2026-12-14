"""EXP047 independent source/timing receipt integrity and negative controls."""
import copy
import json
from pathlib import Path
import unittest

from experiments.source_offset_crossover.audit import (
    audit_bundle, audit_original, digest,
)

HERE = Path(__file__).resolve().parent


class SourceOffsetReceiptAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = json.loads((HERE / "receipt_047.json").read_text(
            encoding="utf-8"))

    def test_exact_frozen_two_seed_source_and_crossover_success(self):
        results = audit_original()
        self.assertEqual(set(results), {"0", "123"})
        self.assertEqual(set(results["0"]), set(results["123"]))
        self.assertEqual(len(results["0"]), 8)

    def test_single_raw_timing_corruption_rejected(self):
        x = copy.deepcopy(self.bundle)
        x["receipts"][0]["receipt"]["runs"]["empty"]["raw_ns"]["ordinal"][0] += 1
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_even_rehashed_forged_original_observations_rejected(self):
        x = copy.deepcopy(self.bundle)
        row = x["receipts"][1]["receipt"]
        row["runs"]["long_ascii"]["raw_ns"]["original"][0] += 1
        row["raw_timing_sha256"] = digest({
            name: run["raw_ns"] for name, run in row["runs"].items()
        })
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_missing_and_duplicate_seed_jobs_rejected(self):
        for mode in ("remove", "swap"):
            x = copy.deepcopy(self.bundle)
            if mode == "remove":
                x["receipts"].pop()
            else:
                x["receipts"][1]["job_id"] = x["receipts"][0]["job_id"]
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                audit_bundle(x)

    def test_forged_median_and_ratio_rejected(self):
        for field in ("median_ns", "original_over_ordinal"):
            x = copy.deepcopy(self.bundle)
            row = x["receipts"][0]["receipt"]["runs"]["medium_ascii"]
            if field == "median_ns":
                row[field]["original"] += 1
            else:
                row[field] += 0.1
            with self.subTest(field=field), self.assertRaises(ValueError):
                audit_bundle(x)

    def test_missing_rounds_and_wrong_cpu_affinity_rejected(self):
        for kind in ("rounds", "cpus"):
            x = copy.deepcopy(self.bundle)
            r = x["receipts"][1]["receipt"]
            if kind == "rounds":
                r["runs"]["short_swedish"]["raw_ns"]["original"].pop()
            else:
                r["cpus"] = [0, 0]
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                audit_bundle(x)

    def test_forged_code_fixture_and_case_digest_rejected(self):
        for field in ("fixture_sha256", "sources_sha256", "checkout", "python"):
            x = copy.deepcopy(self.bundle)
            x["receipts"][0]["receipt"][field] = "forged"
            with self.subTest(field=field), self.assertRaises(ValueError):
                audit_bundle(x)
        x = copy.deepcopy(self.bundle)
        x["receipts"][0]["receipt"]["cases"]["long_mixed"]["document_sha256"] = "0"*64
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_relaxed_classification_cannot_override_gates(self):
        x = copy.deepcopy(self.bundle)
        x["receipts"][0]["receipt"]["cases"]["long_mixed"]["class"] = "short"
        with self.assertRaises(ValueError):
            audit_bundle(x)

    def test_source_case_and_timing_arm_deletion_rejected(self):
        for kind in ("source", "arm"):
            x = copy.deepcopy(self.bundle)
            r = x["receipts"][0]["receipt"]
            if kind == "source":
                del r["cases"]["short_multibyte"]
            else:
                del r["runs"]["short_multibyte"]["raw_ns"]["ordinal"]
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                audit_bundle(x)


if __name__ == "__main__":
    unittest.main()
