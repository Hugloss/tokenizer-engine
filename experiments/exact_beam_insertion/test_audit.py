"""Corruption gates and source-pinned original EXP039 audit."""
import copy
import json
from pathlib import Path
import unittest

from audit import audit_data, audit_file

RECEIPT = Path(__file__).with_name("receipt_039.json")


class OriginalEvidenceAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = json.loads(RECEIPT.read_text(encoding="utf-8"))

    def reject(self, mutate, *, strict=False):
        changed = copy.deepcopy(self.original)
        mutate(changed)
        with self.assertRaisesRegex(ValueError, "EXP039 receipt"):
            audit_data(changed, strict_original=strict)

    def test_exact_frozen_receipt_and_full_source_recomputation(self):
        self.assertEqual(audit_file(check_sources=True, recompute=True),
                         {"verified_arms": 3, "verified_original_pairs": 27,
                          "strict_original_sha": True, "checked_source_blobs": True,
                          "recomputed_public_evidence": True})

    def test_incorrect_nonmedian_raw_timing_is_rejected(self):
        self.reject(lambda d: d["arms"][0]["raw_pairs"][0].update(
            ordered_ns=d["arms"][0]["raw_pairs"][0]["ordered_ns"] + 19))

    def test_both_raw_timing_and_embedded_hash_changes_are_rejected(self):
        def mutate(d):
            p = d["arms"][2]["raw_pairs"][0]
            p["ordered_ns"] += 5
            from audit import independent_pair_digest
            p["pair_sha256"] = independent_pair_digest(
                d["arms"][2]["name"], 0, p["order"], p["reference_ns"],
                p["ordered_ns"])
        self.reject(mutate, strict=True)

    def test_fake_performance_gain_is_rejected(self):
        self.reject(lambda d: d["arms"][0].update(relative_speedup=5.0))

    def test_dropped_round_is_rejected(self):
        self.reject(lambda d: d["arms"][1]["raw_pairs"].pop())

    def test_round_reordering_is_rejected(self):
        self.reject(lambda d: d["arms"][2]["raw_pairs"].reverse())

    def test_forged_hash_seed_is_rejected(self):
        self.reject(lambda d: d.update(hashseed="123"))

    def test_forged_cpu_affinity_is_rejected(self):
        self.reject(lambda d: d.update(cpu_affinity=[0,1,2]))

    def test_wrong_original_source_identity_is_rejected(self):
        self.reject(lambda d: d.update(source_commit="0"*40))

    def test_wrong_fixture_source_digest_is_rejected(self):
        self.reject(lambda d: d["source"].update(benchmark_sha256="0"*64))

    def test_changed_public_evidence_digest_is_rejected(self):
        self.reject(lambda d: d["arms"][1].update(
            public_identity_sha256="broken"), strict=True)

    def test_forged_work_count_is_rejected(self):
        self.reject(lambda d: d["arms"][1].update(atomic_evaluations=1))

    def test_false_parity_cannot_be_accepted(self):
        self.reject(lambda d: d["arms"][0].update(
            all_full_public_results_equal=False))


if __name__ == "__main__":
    unittest.main()
