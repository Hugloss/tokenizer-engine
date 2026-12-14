"""EXP022: independent audit replay and forged original observation controls."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from audit import check_record, read_receipt


class OriginalReceiptControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_receipt()

    def test_exact_frozen_receipt_and_full_ranking_replay(self):
        outcome = check_record(self.record)
        self.assertEqual((outcome["raw_paired_timings"],
                          outcome["policy_word_comparisons"]), (27, 576))

    def test_timing_pair_change_rejected_even_without_median_change(self):
        altered = deepcopy(self.record)
        altered["arms"][0]["paired_timings"][0]["legacy_cold_ns"] += 1
        with self.assertRaisesRegex(ValueError, "original raw observations"):
            check_record(altered, verify_files=False, verify_graphs=False)

    def test_faked_first_build_cost_rejected(self):
        altered = deepcopy(self.record)
        altered["arms"][2]["source_only_build_once_ns"] += 1
        with self.assertRaisesRegex(ValueError, "original raw observations"):
            check_record(altered, verify_files=False, verify_graphs=False)

    def test_faked_positive_speedup_rejected_independently_of_receipt_hash(self):
        altered = deepcopy(self.record)
        altered["arms"][1]["summary"]["source_only_cold_speedup"] = 100.0
        with self.assertRaisesRegex(ValueError, "timing arithmetic"):
            check_record(altered, verify_receipt_hash=False,
                         verify_files=False, verify_graphs=False)

    def test_missing_arm_and_changed_timing_order_fail(self):
        altered = deepcopy(self.record)
        altered["arms"].pop()
        with self.assertRaisesRegex(ValueError, "missing or duplicated"):
            check_record(altered, verify_receipt_hash=False,
                         verify_files=False, verify_graphs=False)
        altered = deepcopy(self.record)
        altered["arms"][1]["paired_timings"][1]["order"] = "legacy,source_only"
        with self.assertRaisesRegex(ValueError, "timing order"):
            check_record(altered, verify_receipt_hash=False,
                         verify_files=False, verify_graphs=False)

    def test_source_pins_hash_seed_and_cpu_affinity_fail(self):
        for mutation in (
            lambda v: v.update(source_commit="0" * 40),
            lambda v: v.update(hash_seed="123"),
            lambda v: v.update(cpu_affinity=[0]),
            lambda v: v["source_sha256"].update(
                {"src/tokenizer_engine/lexical_source.py": "0" * 64}),
        ):
            altered = deepcopy(self.record)
            mutation(altered)
            with self.assertRaises(ValueError):
                check_record(altered, verify_receipt_hash=False,
                             verify_files=False, verify_graphs=False)

    def test_damaged_saved_receipt_bytes_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            altered = Path(directory) / "changed.json"
            altered.write_text('{"experiment":"022"}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "receipt SHA256"):
                read_receipt(altered)


if __name__ == "__main__":
    unittest.main()
