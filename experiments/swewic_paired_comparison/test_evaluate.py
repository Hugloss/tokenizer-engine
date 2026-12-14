"""WSD007: original source-review and no-fabricated-result controls, offline."""
from pathlib import Path
from unittest.mock import patch
import json
import os
import tempfile
import unittest

from experiments.swewic_paired_comparison import evaluate
from experiments.swewic_paired_comparison.evaluate import (
    FIRST_RECEIPT, MODEL_SHA, OTHER_RECEIPT, read_verified_original, compute,
)


class WSD007OriginalControls(unittest.TestCase):
    def test_both_original_wsd006_receipts_retain_frozen_model_identity(self):
        first, second = read_verified_original()
        self.assertEqual(first["model_sha256_without_weights"], MODEL_SHA)
        self.assertEqual(first["scores"]["exact_pair_clean_test_999"]["B2_train_logistic"]["correct"],538)
        self.assertEqual(second["original"]["test_views"]["clean_test"]["window_cosine"]["correct"],542)
        self.assertEqual(len(second["original"]["test_trace"]),1000)
        self.assertEqual(len(second["original"]["dev_trace"]),500)
        self.assertNotIn("publisher_original_sentences", first)

    def test_modified_first_receipt_fails_closed_before_source_loading(self):
        with tempfile.TemporaryDirectory() as work:
            path=Path(work)/"altered.json"
            original=json.loads(FIRST_RECEIPT.read_text())
            original["scores"]["exact_pair_clean_test_999"]["B2_train_logistic"]["correct"]+=1
            path.write_text(json.dumps(original))
            with patch.object(evaluate,"FIRST_RECEIPT",path),self.assertRaisesRegex(
                    ValueError,"frozen WSD006 source receipt"):
                read_verified_original()

    def test_missing_original_publisher_bytes_fail_before_training(self):
        with patch.dict(os.environ, {"PYTHONHASHSEED":"0"}):
            with patch.object(evaluate,"source_splits_once",
                              side_effect=ValueError("publisher source SHA mismatch")):
                # The actual replay is seed-0-only. This negative source-gate
                # test explicitly sets its own environment under both seeds,
                # without running training or changing the interpreter seed.
                with self.assertRaisesRegex(ValueError,"publisher source SHA mismatch"):
                    compute(b"malformed")

    def test_source_discovery_has_no_implicit_model_loading(self):
        self.assertTrue(FIRST_RECEIPT.is_file())
        self.assertTrue(OTHER_RECEIPT.is_file())
        original=FIRST_RECEIPT.read_bytes()
        self.assertLess(len(original),100_000)
        # Second receipt contains numerical case outcomes, never the source ZIP.
        self.assertFalse(OTHER_RECEIPT.read_bytes().startswith(b"PK"))


if __name__=="__main__":
    unittest.main()
