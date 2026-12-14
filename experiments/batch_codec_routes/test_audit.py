"""EXP043: tamper-resistant raw timing and source-identity qualification."""

import copy
import json
from pathlib import Path
import unittest

from audit import audit, inspect


DIR=Path(__file__).resolve().parent


class Exp043AuditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=json.loads((DIR/"receipt_043_seed0.json").read_text())
        cls.b=json.loads((DIR/"receipt_043_seed123.json").read_text())

    def test_both_original_complete_unselected_seed_receipts(self):
        for seed in ("0","123"):
            with self.subTest(seed=seed):
                result=audit(DIR/f"receipt_043_seed{seed}.json")
                self.assertEqual(result["raw_original_timing_samples"],140)
                self.assertEqual(result["complete_exact_route_equalities"],1632)
                self.assertTrue(result["preregistered_guard_passed"])
        self.assertNotEqual(
            self.a["sentencepiece_model"]["model_sha256"],
            self.b["sentencepiece_model"]["model_sha256"],
        )
        self.assertEqual(
            [x["full_route_sha256"] for x in self.a["scenarios"]],
            [x["full_route_sha256"] for x in self.b["scenarios"]],
        )

    def test_candidate_git_sha_mutation_rejected(self):
        bad=copy.deepcopy(self.a)
        bad["checkout"]="0"*40
        with self.assertRaisesRegex(ValueError,"source"):
            inspect(bad)

    def test_original_source_sha_mutation_rejected(self):
        bad=copy.deepcopy(self.a)
        bad["source_sha256"]["src/tokenizer_engine/compiled_route_batch.py"]="0"*64
        with self.assertRaisesRegex(ValueError,"source SHA"):
            inspect(bad)

    def test_wrong_trained_real_codec_file_identity_rejected(self):
        bad=copy.deepcopy(self.a)
        bad["sentencepiece_model"]["model_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"codec identity"):
            inspect(bad)

    def test_changed_training_input_sha_rejected(self):
        bad=copy.deepcopy(self.a)
        bad["sentencepiece_model"]["training_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"training text"):
            inspect(bad)

    def test_changed_single_original_nonmedian_timing_rejected(self):
        bad=copy.deepcopy(self.a)
        # An early nonmedian observation previously escaped weak audits.
        samples=bad["scenarios"][0]["raw_ns"]["baseline_ns"]
        samples[samples.index(max(samples))]+=1
        with self.assertRaisesRegex(ValueError,"timing SHA"):
            inspect(bad)

    def test_missing_original_timing_rejected(self):
        bad=copy.deepcopy(self.a)
        bad["scenarios"][0]["raw_ns"]["baseline_ns"].pop()
        with self.assertRaisesRegex(ValueError,"raw timing"):
            inspect(bad)

    def test_forged_speedup_rejected(self):
        bad=copy.deepcopy(self.b)
        bad["scenarios"][0]["cold_speedup"]=999.0
        with self.assertRaisesRegex(ValueError,"speedup"):
            inspect(bad)

    def test_unique_control_is_mandatory(self):
        bad=copy.deepcopy(self.b)
        bad["scenarios"].pop()
        with self.assertRaisesRegex(ValueError,"scenario grid"):
            inspect(bad)

    def test_forged_callback_savings_rejected(self):
        bad=copy.deepcopy(self.b)
        bad["scenarios"][0]["reuse_encoder_calls"]=0
        with self.assertRaisesRegex(ValueError,"callback"):
            inspect(bad)

    def test_route_output_digest_mutation_rejected(self):
        bad=copy.deepcopy(self.b)
        bad["scenarios"][5]["full_route_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"route identity"):
            inspect(bad)

    def test_unequal_underlying_model_sha_not_normalized(self):
        self.assertEqual(self.a["sentencepiece_model"]["library_version"],"0.2.1")
        self.assertEqual(self.b["sentencepiece_model"]["library_version"],"0.2.1")
        self.assertNotEqual(
            self.a["sentencepiece_model"]["model_sha256"],
            self.b["sentencepiece_model"]["model_sha256"]
        )


if __name__=="__main__":
    unittest.main()
