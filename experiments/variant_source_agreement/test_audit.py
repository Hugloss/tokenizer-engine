import json
from hashlib import sha256
import unittest

from audit import audit, HERE


class EvidenceAuditTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((HERE / "VERIFICATION_055.json").read_text(encoding="utf-8"))
        self.receipt = (HERE / "receipt_055.json").read_bytes()

    def test_exact(self):
        audit()

    def test_receipt_mutation(self):
        with self.assertRaisesRegex(ValueError, "receipt digest"):
            audit(receipt=self.receipt + b" ")

    def test_changed_rows_with_matching_digest(self):
        obj = json.loads(self.receipt)
        obj["rows"][0]["arms"]["all_agreement"]["predicted"] = "auto"
        bad = (json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
        self.manifest["receipt_sha256"] = sha256(bad).hexdigest()
        with self.assertRaisesRegex(ValueError, "row replay differs"):
            audit(manifest=self.manifest, receipt=bad)

    def test_prior_source_pin(self):
        self.manifest["source_sha256"]["src/tokenizer_engine/swedish_ascii_variants.py"] = "0"*64
        with self.assertRaisesRegex(ValueError, "source digest mismatch"):
            audit(manifest=self.manifest)

    def test_missing_pin(self):
        del self.manifest["source_sha256"]["src/tokenizer_engine/variant_retrieval.py"]
        with self.assertRaisesRegex(ValueError, "incomplete source"):
            audit(manifest=self.manifest)
