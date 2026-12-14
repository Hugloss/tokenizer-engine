"""WSD006 source-independent arithmetic audit and original receipt tamper checks."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from experiments.swewic_context_baselines.audit import (
    REAL_SHA256, BENCH_SHA256, REAL_PATH, BENCH_PATH,
    audit_original, check_real, check_benchmark, read_original,
)


class WSD006PreservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.real = read_original(REAL_PATH, REAL_SHA256)
        cls.bench = read_original(BENCH_PATH, BENCH_SHA256)

    def test_exact_frozen_source_and_receipts_pass(self):
        report = audit_original()
        self.assertEqual(report["accuracy_correct"], 538)
        self.assertEqual(report["accuracy_total"], 999)
        self.assertEqual(report["source_blobs_checked"], 8)
        self.assertAlmostEqual(
            report["component_speedups"]["speedup_cold"], 2.3322224751043854)

    def test_paired_majority_comparison_avoids_false_significance(self):
        result = check_real(self.real, source_check=False)
        self.assertEqual(result["improved_cases"], 294)
        self.assertEqual(result["harmed_cases"], 256)
        self.assertEqual(result["net_gain"], 38)
        self.assertGreater(result["exact_two_sided_p"], 0.05)
        self.assertLess(result["exact_two_sided_p"], 0.20)

    def test_raw_receipt_changed_by_one_byte_is_rejected(self):
        with tempfile.TemporaryDirectory() as work:
            for original,digest in ((REAL_PATH, REAL_SHA256),
                                    (BENCH_PATH, BENCH_SHA256)):
                path=Path(work)/original.name
                path.write_bytes(original.read_bytes()+b" ")
                with self.subTest(path=path),self.assertRaisesRegex(
                        ValueError,"original raw receipt"):
                    read_original(path,digest)

    def test_changed_heldout_accuracy_fails_independent_math(self):
        changed=deepcopy(self.real)
        changed["scores"]["exact_pair_clean_test_999"]["B2_train_logistic"]["correct"] += 1
        with self.assertRaisesRegex(ValueError,"confusion"):
            check_real(changed, source_check=False)

    def test_faked_model_training_or_threshold_rejected(self):
        for key,value in (
            ("model_sha256_without_weights","0"*64),
            ("selected_threshold_dev_only",0.4),
            ("train_steps",249),
            ("generative_tokenizer_quality_claim",True),
        ):
            changed=deepcopy(self.real); changed[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                check_real(changed,source_check=False)

    def test_missing_cohort_or_missing_negative_predictions_rejected(self):
        changed=deepcopy(self.real)
        changed["scores"].pop("router_eligible_clean_test_997")
        with self.assertRaisesRegex(ValueError,"cohort"):
            check_real(changed,source_check=False)
        changed=deepcopy(self.real)
        changed["scores"]["exact_pair_clean_test_999"]["B0_always_same"]["negative_correct"]=1
        with self.assertRaises(ValueError):
            check_real(changed,source_check=False)

    def test_changing_nonmedian_timing_still_rejected_by_raw_digest(self):
        changed=deepcopy(self.bench)
        changed["timings"][0]["baseline_ns"]+=1
        with self.assertRaises(ValueError):
            # The *independently recomputed median* would not detect a
            # nonmedian alteration: the separately pinned raw SHA must.
            # Build the altered file and demand exact original read rejection.
            with tempfile.TemporaryDirectory() as tmp:
                import json
                path=Path(tmp)/"altered.json"
                path.write_text(json.dumps(changed)+"\n")
                read_original(path,BENCH_SHA256)

    def test_forged_speedup_or_workload_rejected(self):
        changed=deepcopy(self.bench)
        changed["summary"]["cold_speedup"]=100.0
        with self.assertRaisesRegex(ValueError,"arithmetic"):
            check_benchmark(changed)
        changed=deepcopy(self.bench)
        changed["authored_fictional_pairs"]=999
        with self.assertRaises(ValueError):
            check_benchmark(changed)


if __name__=="__main__":
    unittest.main()
