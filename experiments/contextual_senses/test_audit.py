"""Independent receipt corruption controls."""

import copy
import unittest
from audit import audit, load_receipt
import json
import lzma
from pathlib import Path
from tempfile import TemporaryDirectory
from benchmark import run


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = run()

    def test_xz_single_stream_and_corrupt_controls(self):
        data = (json.dumps(self.original, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
        with TemporaryDirectory() as folder:
            f = Path(folder) / "receipt.json.xz"
            f.write_bytes(lzma.compress(data))
            self.assertEqual(audit(load_receipt(f))["rows"], 123)
            f.write_bytes(f.read_bytes() + b"junk")
            with self.assertRaisesRegex(ValueError, "concatenated"):
                load_receipt(f)
            f.write_bytes(b"not xz")
            with self.assertRaisesRegex(ValueError, "corrupt"):
                load_receipt(f)

    def test_exact_receipt_passes(self):
        self.assertEqual(audit(self.original)["mentions"], 41)

    def test_missing_row_rejected(self):
        wrong = copy.deepcopy(self.original)
        wrong["rows"].pop()
        with self.assertRaisesRegex(ValueError, "missing prediction"):
            audit(wrong)

    def test_label_forgery_rejected(self):
        wrong = copy.deepcopy(self.original)
        wrong["rows"][0]["gold"] = "demolition"
        with self.assertRaisesRegex(ValueError, "fixture"):
            audit(wrong)

    def test_score_forgery_rejected(self):
        wrong = copy.deepcopy(self.original)
        row = next(r for r in wrong["rows"] if r["arm"] == "hybrid_selective")
        row["scores"][0]["score"] += 0.1
        with self.assertRaisesRegex(ValueError, "arithmetic"):
            audit(wrong)

    def test_rewrite_forgery_rejected(self):
        wrong = copy.deepcopy(self.original)
        wrong["rows"][0]["rendered_single"] = "not original"
        with self.assertRaisesRegex(ValueError, "replacement"):
            audit(wrong)

    def test_missing_source_rejected(self):
        wrong = copy.deepcopy(self.original)
        wrong["source_sha256"]["src/tokenizer_engine/sense_fusion.py"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "source hash"):
            audit(wrong)

    def test_coverage_forgery_rejected(self):
        wrong = copy.deepcopy(self.original)
        wrong["summaries"]["test"]["hybrid_selective"]["coverage"] = 1.0
        with self.assertRaisesRegex(ValueError, "metric"):
            audit(wrong)


if __name__ == "__main__":
    unittest.main()
