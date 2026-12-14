"""EXP029: independent source, timing, parity and negative-result corruption controls."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from audit import (
    check_record, original_receipt, ORIGINAL_SHA256,
)


class OriginalEXP029Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=original_receipt()

    def test_exact_frozen_source_and_full_model_outputs(self):
        report=check_record(self.original)
        self.assertEqual((report["original_raw_paired_timing_rounds"],
                          report["full_original_model_snapshot_comparisons"]),
                         (36,29))  # 1+4+8+16
        self.assertTrue(report["cold_speedups"]["16"]>1.05)
        self.assertTrue(report["cold_speedups"]["1"]<1.)

    def test_original_nonmedian_timing_change_rejected(self):
        tampered=deepcopy(self.original)
        tampered["arms"][0]["paired_timings"][0]["repeated_source_ns"]+=1
        with self.assertRaisesRegex(ValueError,"raw observations"):
            check_record(tampered,verify_files=False,verify_outputs=False)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"receipt.json"
            p.write_bytes(Path(__file__).with_name("receipt_029.json").read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"SHA256"):
                original_receipt(p)

    def test_forged_speedup_and_regression_flags_rejected(self):
        for key,value in (
            ("compiled_cold_speedup",1000.),
            ("cold_meets_1_05x_gate",True),
            ("compiled_cold_regression",False),
        ):
            tampered=deepcopy(self.original)
            tampered["arms"][0]["summary"][key]=value
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,"timing arithmetic"):
                check_record(tampered,verify_files=False,
                             verify_outputs=False,verify_raw_receipt=False)

    def test_source_pins_changed_or_promoted_model_fails(self):
        for mutation in (
            lambda r:r.update(source_commit="0"*40),
            lambda r:r.update(cpu_affinity=[0]),
            lambda r:r.update(language_model_quality_claim=True),
            lambda r:r.update(original_swedish_examples_or_model_fits=100),
            lambda r:r.update(source_sha256={"fake":"0"*64}),
        ):
            tampered=deepcopy(self.original)
            mutation(tampered)
            with self.assertRaises(ValueError):
                check_record(tampered,verify_files=False,verify_outputs=False,
                             verify_raw_receipt=False)

    def test_missing_arm_and_changed_timing_order_fail(self):
        tampered=deepcopy(self.original)
        tampered["arms"].pop()
        with self.assertRaisesRegex(ValueError,"missing original width"):
            check_record(tampered,verify_files=False,verify_outputs=False,
                         verify_raw_receipt=False)
        tampered=deepcopy(self.original)
        tampered["arms"][1]["paired_timings"][1]["order"]="repeated,cold"
        with self.assertRaisesRegex(ValueError,"timing order"):
            check_record(tampered,verify_files=False,verify_outputs=False,
                         verify_raw_receipt=False)

    def test_forged_model_output_or_gold_identifiers_rejected(self):
        for key,value in (
            ("gold_sha256","f"*64),
            ("source_case_ids_sha256","a"*64),
        ):
            tampered=deepcopy(self.original);tampered[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                check_record(tampered,verify_files=False,verify_outputs=False,
                             verify_raw_receipt=False)
        tampered=deepcopy(self.original)
        tampered["arms"][3]["model_snapshot_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"model checksum"):
            check_record(tampered,verify_files=False,verify_outputs=False,
                         verify_raw_receipt=False)

    def test_original_digest_constant_and_no_hidden_corpus(self):
        self.assertEqual(ORIGINAL_SHA256,
                         "1e75920e979b53896c5f3e408cff6b5375e1439c862d6ac0cee8ec6830ec55fb")
        self.assertFalse(self.original["language_model_quality_claim"])
        self.assertEqual(self.original["original_swedish_examples_or_model_fits"],0)


if __name__=="__main__":
    unittest.main()
