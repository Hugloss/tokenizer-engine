"""EXP019 independently authored receipt auditor mutation controls.

No runtime tokenizer/real Swedish claims; these synthetic receipts intentionally
exercise the audit protocol without manufacturing benchmark observations.
"""

import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from audit import LABELS, SOURCES, audit_receipt, read_receipt


def fixture():
    scenarios = []
    for idx, label in enumerate(LABELS):
        cold = idx == 2
        observations = []
        for i in range(9):
            observations.append({
                "pair": i,
                "order": ["direct", "reuse"] if i % 2 == 0 else ["reuse", "direct"],
                "direct_ns": 1000 + i,
                "reuse_ns": (1200 if cold else 800) + i,
            })
        median_d = observations[4]["direct_ns"]
        median_r = observations[4]["reuse_ns"]
        calls_left = {"encode": 100, "decode": 100,
                      "encode_hits": 0, "decode_hits": 0, "skipped": 0}
        calls_right = {"encode": 100 if cold else 40,
                       "decode": 100 if cold else 40,
                       "encode_hits": 0 if cold else 60,
                       "decode_hits": 0 if cold else 60, "skipped": 0}
        scenarios.append({
            "scenario": label,
            "cpu_digest_iterations": 48 if idx == 1 else 0,
            "decisions_per_arm": 313 * (1 if cold else 4),
            "preflight": {
                "direct": {"signature_sha256": "a" * 64, "calls": calls_left},
                "reuse": {"signature_sha256": "a" * 64, "calls": calls_right},
            },
            "timings": observations,
            "observations_sha256": hashlib.sha256(json.dumps(
                observations, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")).hexdigest(),
            "median_direct_ns": median_d, "median_reuse_ns": median_r,
            "median_speedup": median_d / median_r,
            "improved": median_r < median_d,
        })
    return {
        "schema_version": 1, "experiment": "EXP019",
        "environment": {"cpu_affinity": [0, 1], "timing_unit": "nanoseconds"},
        "workload": {
            "source": "independently authored toy roots; NOT natural labels",
            "root_count": 37, "word_count": 313,
            "depths": [1, 3, 8, 16], "paired_rounds": 9,
            "lexical_decisions_built_once_per_word": True,
        },
        "source_sha256": {name: "0" * 64 for name in SOURCES},
        "scenarios": scenarios,
    }


class AuditControls(unittest.TestCase):
    def test_valid_synthetic_receipt_is_internally_consistent(self):
        report = audit_receipt(fixture(), check_sources=False)
        self.assertEqual(list(report), list(LABELS))
        self.assertFalse(report["cold_single_k3"]["improved"])
        self.assertTrue(report["cheap_repeat_k1_3_8_16"]["improved"])

    def test_timing_tamper_in_nonmedian_pair_fails(self):
        row = fixture()
        row["scenarios"][0]["timings"][0]["direct_ns"] += 1
        with self.assertRaisesRegex(ValueError, "individual raw timing"):
            audit_receipt(row, check_sources=False)

    def test_false_negative_reframing_is_rejected(self):
        row = fixture()
        row["scenarios"][2]["improved"] = True
        with self.assertRaisesRegex(ValueError, "misreported speedup"):
            audit_receipt(row, check_sources=False)

    def test_selected_route_parity_failure_is_rejected(self):
        row = fixture()
        row["scenarios"][0]["preflight"]["reuse"]["signature_sha256"] = "b" * 64
        with self.assertRaisesRegex(ValueError, "different selected routes"):
            audit_receipt(row, check_sources=False)

    def test_performance_without_physical_call_savings_is_rejected(self):
        row = fixture()
        row["scenarios"][1]["preflight"]["reuse"]["calls"]["encode"] = 100
        with self.assertRaisesRegex(ValueError, "callback work"):
            audit_receipt(row, check_sources=False)

    def test_duplicate_json_keys_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "dupe.json"
            p.write_text('{"schema_version":1,"schema_version":2}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                read_receipt(p)

    def test_forced_source_identity_check_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises((FileNotFoundError, ValueError)):
                audit_receipt(fixture(), source_root=Path(tmp), check_sources=True)

    def test_cpu_count_and_stale_medians_fail(self):
        row = fixture()
        row["environment"]["cpu_affinity"] = [0]
        with self.assertRaisesRegex(ValueError, "two actual CPU"):
            audit_receipt(row, check_sources=False)
        row = fixture()
        row["scenarios"][0]["median_reuse_ns"] += 1
        with self.assertRaisesRegex(ValueError, "median does not match"):
            audit_receipt(row, check_sources=False)

    def test_wrong_workload_and_missing_pair_are_rejected(self):
        row = fixture()
        row["workload"]["word_count"] = 312
        with self.assertRaisesRegex(ValueError, "frozen workload"):
            audit_receipt(row, check_sources=False)
        row = fixture()
        row["scenarios"][0]["timings"].pop()
        with self.assertRaisesRegex(ValueError, "raw paired timings"):
            audit_receipt(row, check_sources=False)


if __name__ == "__main__":
    unittest.main()
